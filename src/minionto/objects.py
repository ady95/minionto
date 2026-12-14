"""Object Engine · Link Engine — 온톨로지 이름으로 객체를 조회하고 링크를 따라간다

    client = OntologyClient.open("examples/library/ontology.yaml")
    loans = (client.objects("Loan")
             .where({"field": "returned_at", "op": "is_null"})
             .where({"field": "book.status", "op": "eq", "value": "대출중"})
             .order_by("loaned_at"))
    print(loans.sql())            # 생성된 SQL 확인
    for loan in loans.limit(5):
        print(loan, loan.member.name)                  # 링크 따라가기

사용하는 쪽은 테이블·컬럼·조인 키를 몰라도 된다. 업무 용어(객체·속성·링크)만 쓴다.
"""

from __future__ import annotations

from collections.abc import Iterator
from datetime import date, datetime
from pathlib import Path
from typing import Any


from . import sqlbuild as sql
from .backends import Backend, connect, wrap
from .loader import load
from .metamodel import Condition, LinkQuantifier, Ontology
from .query import Bindings, Compiler, QueryError, Scope, coerce
from .schema import LinkEnd, Schema
from .validator import RESERVED_NAMES

AGGREGATES = {"count", "sum", "avg", "min", "max"}


class OntologyClient:
    """온톨로지 정의 + DB 연결. 모든 조회의 출발점."""

    def __init__(self, onto: Ontology, url: str | None = None, *,
                 today: date | str | None = None, actor: dict | None = None,
                 base_dir: str | Path | None = None, function_sources: dict[str, str] | None = None,
                 conn: Any = None):
        """conn: 이미 열어 둔 연결을 같이 쓴다. 다른 클라이언트의 `client.db` 를 넘기면 같은 트랜잭션 안에서
        두 정의를 함께 돌릴 수 있다 (예: 초안 정의를 운영 DB 에 대 보고 통째로 롤백). 빌려 쓴 연결은 닫지 않는다."""
        self.onto = onto
        self.base_dir = Path(base_dir) if base_dir else None   # functions.py 를 찾는 위치
        self.function_sources = function_sources or {}         # Registry 에 저장된 구현 코드
        self.schema = Schema(onto)
        self._url = url                         # 생략하면 연결할 때 .env 에서 읽는다
        self.today = date.fromisoformat(today) if isinstance(today, str) else today
        self.actor = actor or {}
        self._db: Backend | None = wrap(conn) if conn is not None else None
        self._borrowed = conn is not None       # 빌려 쓴 연결이면 close() 가 닫지 않는다
        self.query_log: list[str] = []          # 실행한 SQL (교육·디버깅용)

    @classmethod
    def open(cls, path: str | Path, url: str | None = None, **kw) -> OntologyClient:
        return cls(load(path), url, base_dir=Path(path).resolve().parent, **kw)

    # ------------------------------------------------------------------ 연결
    @property
    def db(self) -> Backend:
        """DB 백엔드 — 엔진 모듈은 이것으로 실행한다 (execute · transaction · table)"""
        if self._db is None or (self._db.closed and not self._borrowed):
            from .db import database_url
            self._db = connect(database_url(self.onto, self._url))
        return self._db

    @property
    def dialect(self) -> sql.Dialect:
        """SQL 표기 규칙. 연결하기 전에는 접속 URL 로 정하고, 접속 정보가 없으면 PostgreSQL 표기를 쓴다"""
        if self._db is not None:
            return self._db.sql_dialect
        from .backends import dialect_for
        from .db import database_url
        try:
            return dialect_for(database_url(self.onto, self._url))
        except RuntimeError:                             # 접속 정보가 없다
            return sql.POSTGRES

    @property
    def conn(self) -> Any:
        """드라이버의 원래 연결 (PostgreSQL 이면 psycopg 연결)"""
        return self.db.raw

    def close(self) -> None:
        if self._db is not None and not self._borrowed:
            self._db.close()

    def __enter__(self) -> OntologyClient:
        return self

    def __exit__(self, *exc) -> None:
        self.close()

    def fetch(self, query: sql.Composable) -> list[dict]:
        self.query_log.append(self.db.as_string(query))
        return self.db.execute(query).fetchall()

    # ------------------------------------------------------------------ Function · Action
    @property
    def functions(self):
        """Function Engine — client.functions.call("can_borrow", member="M001")"""
        if getattr(self, "_functions", None) is None:
            from .functions import FunctionEngine
            self._functions = FunctionEngine(self)
        return self._functions

    @property
    def policy(self):
        """Policy Engine — 행·속성 정책과 판단 기록"""
        if getattr(self, "_policy", None) is None:
            from .policy import PolicyEngine
            self._policy = PolicyEngine(self)
        return self._policy

    @property
    def actions(self):
        """Action Engine — client.actions.apply("lend_book", "B002", actor=...)"""
        if getattr(self, "_actions", None) is None:
            from .actions import ActionEngine
            self._actions = ActionEngine(self)
        return self._actions

    # ------------------------------------------------------------------ 진입점
    def objects(self, object_type: str) -> ObjectSet:
        if object_type not in self.onto.object_types:
            raise QueryError(f"객체 타입 '{object_type}' 이 없습니다 "
                             f"(있는 타입: {', '.join(self.onto.object_types)})")
        return ObjectSet(self, object_type)

    def get(self, object_type: str, pk: Any, actor: dict | None = None) -> OntoObject | None:
        """actor 를 주면 그 실행자에게 보이는 범위에서 찾는다"""
        ot = self.onto.object_types[object_type]
        q = self.objects(object_type).where(**{ot.source.primary_key: pk})
        return (q.secure(actor) if actor else q).first()

    def bindings(self, params: dict | None = None, actor: dict | None = None) -> Bindings:
        return Bindings(actor=self.actor_view(actor if actor is not None else self.actor), params=params or {},
                        today=self.today, now=self.now())

    def actor_view(self, actor: dict | None) -> dict:
        """$actor.* 에 쓸 값. actor_profile 의 속성은 호출자가 준 값을 버리고 실행자 객체에서 읽는다"""
        prof = self.onto.actor_profile
        if not actor or prof is None:
            return actor or {}
        view = {k: v for k, v in actor.items() if k not in prof.attributes}
        row = None
        if prof.roles is None or actor.get("role") in prof.roles:
            ot = self.onto.object_types[prof.object_type]
            col = {a: ot.properties[a].column or a for a in prof.attributes}
            pk = ot.properties[ot.source.primary_key].column or ot.source.primary_key
            row = self.db.execute(sql.SQL("SELECT {} FROM {} WHERE {} = %s").format(
                sql.SQL(", ").join(sql.Identifier(c) for c in col.values()), sql.Identifier(ot.source.table),
                self.dialect.cast_text(sql.Identifier(pk))), (str(actor.get("id")),)).fetchone()
        for a in prof.attributes:                          # 객체가 없으면 None — 그 값을 쓰는 조건은 거짓이 된다
            view[a] = row[ot.properties[a].column or a] if row else None
        return view

    def now(self) -> datetime:
        """$now. 기준일(today)을 정했으면 그 날짜의 현재 시각 — 시나리오 날짜와 기록 시각을 맞춘다"""
        now = datetime.now()
        return datetime.combine(self.today, now.time()) if self.today else now


def to_condition(cond: Condition | dict | None = None, **eq: Any) -> list[Condition]:
    """where() 인자를 조건식 목록으로: dict·Condition 또는 속성=값 키워드(eq)"""
    out: list[Condition] = []
    if cond is not None:
        out.append(cond if isinstance(cond, Condition) else Condition.model_validate(cond))
    for k, v in eq.items():
        if isinstance(v, (list, tuple, set)):
            out.append(Condition(field=k, op="in", value=list(v)))
        elif v is None:
            out.append(Condition(field=k, op="is_null"))
        else:
            out.append(Condition(field=k, op="eq", value=v))
    return out


class ObjectSet:
    """같은 타입 객체의 집합을 '정의'한다. 실행(all·count 등) 전까지 DB를 읽지 않는다.

    where·pivot·order_by·limit 는 원본을 바꾸지 않고 새 ObjectSet 을 돌려준다.
    """

    def __init__(self, client: OntologyClient, object_type: str, conditions: tuple[Condition, ...] = (),
                 order: tuple[tuple[str, bool], ...] = (), limit_: int | None = None, offset_: int = 0,
                 params: dict | None = None, actor: dict | None = None, viewer: dict | None = None):
        self.client = client
        self.object_type = object_type
        self.conditions = conditions
        self.order = order
        self._limit = limit_
        self._offset = offset_
        self.params = params or {}
        self.actor = actor                      # None 이면 client.actor
        self.viewer = viewer                    # 이 실행자의 권한 정책으로 제한된 집합

    def _copy(self, **kw) -> ObjectSet:
        base = dict(conditions=self.conditions, order=self.order, limit_=self._limit,
                    offset_=self._offset, params=self.params, actor=self.actor, viewer=self.viewer)
        base.update(kw)
        return ObjectSet(self.client, self.object_type, **base)

    def __repr__(self) -> str:
        return f"<ObjectSet {self.object_type} 조건 {len(self.conditions)}개>"

    # ------------------------------------------------------------------ 집합 정의
    def where(self, cond: Condition | dict | None = None, /, **eq: Any) -> ObjectSet:
        """조건 추가 (AND). 예: where(status="대출가능"), where({"some": {...}})"""
        return self._copy(conditions=self.conditions + tuple(to_condition(cond, **eq)))

    def bind(self, **params: Any) -> ObjectSet:
        """조건식 안의 $params.<이름> 값을 정한다"""
        return self._copy(params={**self.params, **params})

    def as_actor(self, actor: dict) -> ObjectSet:
        """조건식 안의 $actor.* 값을 정한다 (Action 실행자). 권한 정책은 적용하지 않는다"""
        return self._copy(actor=actor)

    def secure(self, actor: dict) -> ObjectSet:
        """이 실행자에게 보이는 범위로 제한한다: 행 정책 조건을 덧붙이고, 감춘 속성은 결과에서
        빼며, 감춘 속성을 조건·정렬·선택에 쓰면 거부한다. 링크를 따라가도(pivot) 유지된다."""
        return self._copy(actor=actor, viewer=actor)

    def pivot(self, link: str) -> ObjectSet:
        """링크로 이어진 객체 집합으로 이동 (Search Around)

        objects("Member").where(member_id="M001").pivot("loans")
          = M001 회원의 대출들
        구현: 도착 타입 기준 '역방향 링크로 되돌아가면 원래 집합에 속하는가' (EXISTS)
        """
        if self._limit is not None or self._offset:
            raise QueryError("limit/offset 이 걸린 집합은 pivot 할 수 없습니다 (조건만 이어진다)")
        schema = self.client.schema
        end = schema.links[self.object_type].get(link)
        if end is None:
            raise QueryError(f"'{self.object_type}' 에 '{link}' 링크가 없습니다 "
                             f"(있는 링크: {', '.join(schema.links[self.object_type]) or '없음'})")
        back = reverse_end(schema, end)
        conds = list(self.conditions)
        if self.viewer:                         # 출발 집합도 보이는 범위로 (보이는 객체에서 이어진 것만)
            conds += [c for _, c in self.client.policy.row_rules(self.object_type, self.viewer)]
        where = Condition(all_=conds) if conds else None
        cond = Condition(some=LinkQuantifier(link=back.name, where=where))
        return ObjectSet(self.client, end.target, (cond,), params=self.params, actor=self.actor,
                         viewer=self.viewer)

    def order_by(self, *paths: str) -> ObjectSet:
        """정렬. '-due_date' 처럼 앞에 - 를 붙이면 내림차순. 단일 값 경로만 가능"""
        return self._copy(order=self.order + tuple((p.lstrip("-"), p.startswith("-")) for p in paths))

    def limit(self, n: int) -> ObjectSet:
        return self._copy(limit_=n)

    def offset(self, n: int) -> ObjectSet:
        return self._copy(offset_=n)

    # ------------------------------------------------------------------ SQL 생성
    def _compile(self, select: list[tuple[str, str]] | None = None, group: list[str] | None = None,
                 aggregates: list[tuple[str, str, str | None]] | None = None,
                 paged: bool = True, types: dict | None = None) -> sql.Composable:
        """select: (경로, 별칭) · group: 그룹 경로 · aggregates: (별칭, 함수, 경로)
        types 를 주면 결과 컬럼의 {별칭: (속성 타입, 집계 함수)} 를 채운다 (읽은 값을 변환할 때 쓴다)"""
        types = {} if types is None else types
        comp = Compiler(self.client.schema, self.client.bindings(self.params, self.actor), self.client.dialect)
        scope = comp.scope(self.object_type)
        ot = self.client.onto.object_types[self.object_type]

        conditions, hidden = list(self.conditions), {}
        if self.viewer:                         # 권한 정책 집행
            pol, v, t = self.client.policy, self.viewer, self.object_type
            for c in self.conditions:
                pol.check_condition(t, c, v)
            for path, _ in self.order:
                pol.check_path(t, path, v, "정렬")
            for path, _ in select or []:
                pol.check_path(t, path, v, "선택")
            for path in group or []:
                pol.check_path(t, path, v, "그룹")
            for _, _, path in aggregates or []:
                if path:
                    pol.check_path(t, path, v, "집계")
            conditions += [c for _, c in pol.row_rules(t, v)]
            hidden = pol.hidden(t, v)

        cols: list[sql.Composable] = []
        if select is None and group is None:
            select = [(p, p) for p in ot.properties if p not in hidden]
        for path, alias in select or []:
            col, prop = scope.column(path)
            types[alias] = (prop.type, None)
            cols.append(sql.SQL("{} AS {}").format(col, sql.Identifier(alias)))
        group_cols = []
        for path in group or []:
            col, prop = scope.column(path)
            types[path] = (prop.type, None)
            group_cols.append(col)
            cols.append(sql.SQL("{} AS {}").format(col, sql.Identifier(path)))
        for alias, fn, path in aggregates or []:
            arg = sql.SQL("*") if path is None else scope.column(path)[0]
            types[alias] = (scope.column(path)[1].type if path else "integer", fn)
            cols.append(sql.SQL("{}({}) AS {}").format(sql.SQL(fn.upper()), arg, sql.Identifier(alias)))

        where = [comp.condition(c, scope) for c in conditions]
        order = []
        for path, desc in self.order:
            col, prop = scope.column(path)
            if prop.type == "enum":   # enum 은 가나다순이 아니라 정의한 값 순서로 (낮음 < 보통 < 높음)
                col = self.client.dialect.enum_order(col, prop.values)
            order.append(col + sql.SQL(" DESC NULLS LAST" if desc else " ASC"))
        if select is not None and group is None and not aggregates:
            pk_col, _ = scope.column(ot.source.primary_key)   # 결과 순서를 항상 고정
            order.append(pk_col + sql.SQL(" ASC"))

        parts = [sql.SQL("SELECT {}\nFROM {} {}").format(
            sql.SQL(",\n       ").join(cols), sql.Identifier(ot.source.table), sql.Identifier(scope.alias))]
        parts += scope.joins                                    # 경로 해석 중 추가된 LEFT JOIN
        if where:
            parts.append(sql.SQL("WHERE ") + sql.SQL(" AND ").join(where))
        if group_cols:
            parts.append(sql.SQL("GROUP BY ") + sql.SQL(", ").join(group_cols))
        if order:
            parts.append(sql.SQL("ORDER BY ") + sql.SQL(", ").join(order))
        if paged:
            parts += self.client.dialect.limit_offset(self._limit, self._offset)
        return sql.SQL("\n").join(parts)

    def sql(self) -> str:
        return self._compile().as_string(self.client.dialect)

    # ------------------------------------------------------------------ 실행
    def _fetch(self, **kw: Any) -> list[dict]:
        types: dict[str, tuple[str, str | None]] = {}
        rows = self.client.fetch(self._compile(types=types, **kw))
        db = self.client.db
        if db.converts_values:                           # 날짜·금액·boolean 타입이 없는 DB: 속성 타입에 맞게 바꾼다
            for r in rows:
                for alias, (ptype, fn) in types.items():
                    if fn in (None, "min", "max"):
                        r[alias] = db.to_python(ptype, r[alias])
                    elif fn in ("sum", "avg") and ptype == "decimal":
                        r[alias] = db.to_python("decimal", r[alias])
        return rows

    def all(self) -> list[OntoObject]:
        rows = self._fetch()
        hidden = frozenset(self.client.policy.hidden(self.object_type, self.viewer)) if self.viewer else frozenset()
        self._audit(len(rows), hidden, "all")
        return [OntoObject(self.client, self.object_type, r, restricted=hidden, viewer=self.viewer) for r in rows]

    def _audit(self, n: int, hidden, how: str) -> None:
        if self.viewer:
            self.client.policy.log_read(self.viewer, self.object_type, n, list(hidden), how)

    def __iter__(self) -> Iterator[OntoObject]:
        return iter(self.all())

    def first(self) -> OntoObject | None:
        found = self.limit(1).all()
        return found[0] if found else None

    def one(self) -> OntoObject:
        found = self.limit(2).all()
        if len(found) != 1:
            raise QueryError(f"{self.object_type} 객체가 정확히 하나가 아닙니다 ({len(found)}개 이상)")
        return found[0]

    def count(self) -> int:
        """집합의 객체 수 (limit 는 무시)"""
        return self._copy(order=())._fetch(aggregates=[("n", "count", None)], group=[], paged=False)[0]["n"]

    def exists(self) -> bool:
        return self.first() is not None

    def rows(self, *paths: str) -> list[dict]:
        """표 형태 조회. 링크를 거친 속성도 가능: rows("period", "customer.company_name")"""
        rows = self._fetch(select=[(p, p) for p in paths])
        self._audit(len(rows), (), "rows")
        return rows

    def count_by(self, *paths: str) -> list[dict]:
        """그룹별 개수. 예: count_by("member.name")"""
        rows = self._copy(order=())._fetch(group=list(paths), aggregates=[("count", "count", None)], paged=False)
        self._audit(len(rows), (), "count_by")
        return sorted(rows, key=lambda r: (-r["count"], *(str(r[p]) for p in paths)))

    def aggregate(self, **specs: tuple[str, str] | str) -> dict:
        """집계. 예: aggregate(total=("sum", "freight"), n="count")"""
        aggs = []
        for alias, spec in specs.items():
            fn, path = (spec, None) if isinstance(spec, str) else spec
            if fn not in AGGREGATES:
                raise QueryError(f"집계 함수는 {', '.join(sorted(AGGREGATES))} 중 하나입니다")
            aggs.append((alias, fn, path))
        return self._copy(order=())._fetch(aggregates=aggs, group=[], paged=False)[0]


def reverse_end(schema: Schema, end: LinkEnd) -> LinkEnd:
    """같은 링크 타입을 반대 방향에서 부르는 LinkEnd (자기 참조 링크도 forward 로 구분)"""
    for cand in schema.links[end.target].values():
        if cand.link_type == end.link_type and cand.forward != end.forward:
            return cand
    raise QueryError(f"링크 '{end.link_type}' 의 역방향을 찾을 수 없습니다")


class OntoObject:
    """조회된 객체 하나. 속성은 속성명으로, 링크는 링크 이름으로 접근한다.

        loan.loaned_at                속성
        loan.member                   단일 값 링크 → OntoObject (없으면 None)
        book.loans                    여러 값 링크 → ObjectSet (추가 조건을 이어 붙일 수 있음)

    예약 이름(pk, label, object_type, properties, link, to_dict)과 같은 이름의 속성은
    obj["이름"] 으로 읽는다. 엔진 기능과 업무 속성 이름이 부딪히지 않게 하기 위함이다.
    """
    RESERVED = frozenset(RESERVED_NAMES)

    __slots__ = ("_client", "object_type", "properties", "restricted", "_viewer")

    def __init__(self, client: OntologyClient, object_type: str, properties: dict[str, Any], *,
                 restricted: frozenset = frozenset(), viewer: dict | None = None):
        self._client = client
        self.object_type = object_type
        self.properties = properties
        self.restricted = restricted            # 이 실행자에게 감춘 속성
        self._viewer = viewer

    @property
    def _def(self):
        return self._client.onto.object_types[self.object_type]

    @property
    def pk(self) -> Any:
        return self.properties[self._def.source.primary_key]

    @property
    def label(self) -> Any:
        """title_property 값 (사람이 알아보는 이름)"""
        return self.properties.get(self._def.title_property)

    def link(self, name: str) -> ObjectSet:
        """링크 이름으로 이어진 객체 집합 (단일·여러 값 모두 ObjectSet)"""
        pk_name = self._def.source.primary_key
        q = self._client.objects(self.object_type).where(**{pk_name: self.pk})
        return (q.secure(self._viewer) if self._viewer else q).pivot(name)

    def __getattr__(self, name: str) -> Any:
        if name.startswith("_"):
            raise AttributeError(name)
        if name in self.properties:
            return self.properties[name]
        if name in self.restricted:
            from .policy import PolicyError
            raise PolicyError(f"{self.object_type}.{name} 은 이 실행자에게 감춘 속성입니다")
        end = self._client.schema.links[self.object_type].get(name)
        if end is None:
            raise AttributeError(f"'{self.object_type}' 에 '{name}' 속성이나 링크가 없습니다")
        found = self.link(name)
        return found if end.many else found.first()

    def __getitem__(self, name: str) -> Any:
        return self.properties[name]

    def __eq__(self, other: object) -> bool:
        return isinstance(other, OntoObject) and (self.object_type, self.pk) == (other.object_type, other.pk)

    def __hash__(self) -> int:
        return hash((self.object_type, self.pk))

    def __repr__(self) -> str:
        return f"{self.object_type}({self.pk} {self.label!r})"

    def to_dict(self) -> dict[str, Any]:
        return {"$type": self.object_type, "$pk": self.pk, **self.properties}


__all__ = ["OntologyClient", "ObjectSet", "OntoObject", "QueryError", "coerce", "Scope"]
