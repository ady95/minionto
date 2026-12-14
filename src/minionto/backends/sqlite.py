"""SQLite 백엔드 (표준 라이브러리 sqlite3)

PostgreSQL 과 다른 점은 여기에서 흡수한다.

- 쓰기 트랜잭션은 DB 전체에 하나뿐이다. 가장 바깥 트랜잭션을 BEGIN IMMEDIATE 로 시작해 처음부터 쓰기 잠금을
  잡는다. 그래서 행 잠금(FOR UPDATE)·채번 직렬화·감사 사슬 직렬화는 따로 할 일이 없다. 안쪽 트랜잭션은 저장점이다.
- 스키마가 없으므로 엔진 테이블은 이름 앞에 minionto_ 를 붙인다. 도메인 테이블과 같은 파일에 있어야
  변경·이벤트·감사 기록이 한 트랜잭션이 된다.
- 날짜·시각·boolean·decimal·JSON 타입이 없다. 날짜·시각은 ISO 문자열, boolean 은 1/0, JSON 은 텍스트로 저장한다.
  도메인 테이블에서 읽은 값은 온톨로지의 속성 타입에 맞춰 바꾸고(to_python), 엔진 테이블은 컬럼 이름으로 되돌린다.
- 엔진이 기록하는 시각은 UTC, 밀리초 단위다.
"""

from __future__ import annotations

import hashlib
import json
import re
import sqlite3
from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from typing import Any

from ..sqlbuild import SQLITE, Composable
from .base import ENGINE_SCHEMA, REGISTRY_SCHEMA, Backend, dumps_json

MIN_VERSION = (3, 35, 0)                    # RETURNING
NOW = "strftime('%Y-%m-%d %H:%M:%f', 'now')"

ENGINE_DDL = f"""
CREATE TABLE IF NOT EXISTS {ENGINE_SCHEMA}_action_log (
    seq          INTEGER PRIMARY KEY AUTOINCREMENT,
    execution_id TEXT NOT NULL UNIQUE,
    action       TEXT NOT NULL,
    object_type  TEXT NOT NULL,
    target_pk    TEXT NOT NULL,
    actor        TEXT NOT NULL,
    params       TEXT NOT NULL,
    status       TEXT NOT NULL,
    messages     TEXT NOT NULL DEFAULT '[]',
    changes      TEXT NOT NULL DEFAULT '[]',
    approval_id  TEXT,
    error        TEXT,
    prev_hash    TEXT,
    row_hash     TEXT,
    created_at   TEXT NOT NULL DEFAULT ({NOW})
);
CREATE TABLE IF NOT EXISTS {ENGINE_SCHEMA}_approval_requests (
    approval_id    TEXT PRIMARY KEY,
    action         TEXT NOT NULL,
    object_type    TEXT NOT NULL,
    target_pk      TEXT NOT NULL,
    requested_by   TEXT NOT NULL,
    params         TEXT NOT NULL,
    approver_roles TEXT NOT NULL,
    reason         TEXT,
    status         TEXT NOT NULL CHECK (status IN ('pending', 'approved', 'rejected', 'expired')),
    decided_by     TEXT,
    decided_at     TEXT,
    comment        TEXT,
    execution_id   TEXT,
    expires_at     TEXT,
    preview        TEXT NOT NULL DEFAULT '[]',
    created_at     TEXT NOT NULL DEFAULT ({NOW})
);
CREATE TABLE IF NOT EXISTS {ENGINE_SCHEMA}_outbox (
    event_id        INTEGER PRIMARY KEY AUTOINCREMENT,
    event_type      TEXT NOT NULL,
    execution_id    TEXT NOT NULL,
    object_type     TEXT NOT NULL,
    target_pk       TEXT NOT NULL,
    payload         TEXT NOT NULL,
    status          TEXT NOT NULL DEFAULT 'pending',
    attempts        INTEGER NOT NULL DEFAULT 0,
    next_attempt_at TEXT NOT NULL DEFAULT ({NOW}),
    last_error      TEXT,
    created_at      TEXT NOT NULL DEFAULT ({NOW}),
    published_at    TEXT
);
CREATE INDEX IF NOT EXISTS {ENGINE_SCHEMA}_outbox_pending ON {ENGINE_SCHEMA}_outbox (next_attempt_at)
    WHERE status = 'pending';
CREATE TABLE IF NOT EXISTS {ENGINE_SCHEMA}_state_transitions (
    transition_id INTEGER PRIMARY KEY AUTOINCREMENT,
    execution_id  TEXT NOT NULL,
    action        TEXT NOT NULL,
    object_type   TEXT NOT NULL,
    target_pk     TEXT NOT NULL,
    property      TEXT NOT NULL,
    from_state    TEXT,
    to_state      TEXT NOT NULL,
    actor         TEXT NOT NULL,
    created_at    TEXT NOT NULL DEFAULT ({NOW})
);
CREATE INDEX IF NOT EXISTS {ENGINE_SCHEMA}_state_transitions_object
    ON {ENGINE_SCHEMA}_state_transitions (object_type, target_pk);
CREATE TABLE IF NOT EXISTS {ENGINE_SCHEMA}_policy_decisions (
    decision_id  INTEGER PRIMARY KEY AUTOINCREMENT,
    actor        TEXT NOT NULL,
    decision     TEXT NOT NULL CHECK (decision IN ('allow', 'deny')),
    kind         TEXT NOT NULL,
    object_type  TEXT,
    target_pk    TEXT,
    policy       TEXT,
    detail       TEXT NOT NULL DEFAULT '{{}}',
    created_at   TEXT NOT NULL DEFAULT ({NOW})
);
CREATE TABLE IF NOT EXISTS {ENGINE_SCHEMA}_idempotency_keys (
    actor_id         TEXT NOT NULL,
    key              TEXT NOT NULL,
    request_hash     TEXT NOT NULL,
    action           TEXT NOT NULL,
    target_pk        TEXT NOT NULL,
    execution_id     TEXT NOT NULL,
    response         TEXT,
    replays          INTEGER NOT NULL DEFAULT 0,
    created_at       TEXT NOT NULL DEFAULT ({NOW}),
    last_replayed_at TEXT,
    PRIMARY KEY (actor_id, key)
);
CREATE TABLE IF NOT EXISTS {ENGINE_SCHEMA}_event_deliveries (
    subscriber   TEXT NOT NULL,
    event_id     INTEGER NOT NULL,
    status       TEXT NOT NULL CHECK (status IN ('done', 'skipped')),
    result       TEXT,
    execution_id TEXT,
    detail       TEXT,
    processed_at TEXT NOT NULL DEFAULT ({NOW}),
    PRIMARY KEY (subscriber, event_id)
);
"""

SESSION_DDL = f"""
CREATE TABLE IF NOT EXISTS {ENGINE_SCHEMA}_agent_sessions (
    session_key TEXT PRIMARY KEY,
    actor       TEXT NOT NULL,
    state       TEXT NOT NULL,
    created_at  TEXT NOT NULL DEFAULT ({NOW}),
    updated_at  TEXT NOT NULL DEFAULT ({NOW})
);
"""

REGISTRY_DDL = f"""
CREATE TABLE IF NOT EXISTS {REGISTRY_SCHEMA}_ontology_versions (
    name             TEXT NOT NULL,
    version          TEXT NOT NULL,
    status           TEXT NOT NULL CHECK (status IN ('draft', 'active', 'retired')),
    checksum         TEXT NOT NULL,
    source_yaml      TEXT NOT NULL,
    definition       TEXT NOT NULL,
    function_sources TEXT NOT NULL DEFAULT '{{}}',
    registered_by    TEXT NOT NULL,
    registered_at    TEXT NOT NULL DEFAULT ({NOW}),
    activated_by     TEXT,
    activated_at     TEXT,
    notes            TEXT,
    PRIMARY KEY (name, version)
);
CREATE UNIQUE INDEX IF NOT EXISTS {REGISTRY_SCHEMA}_one_active
    ON {REGISTRY_SCHEMA}_ontology_versions (name) WHERE status = 'active';
"""

# 엔진 테이블에서 읽은 값을 되돌리는 기준 — 컬럼 이름 (엔진 테이블을 읽는 SQL 에만 적용한다)
_JSON_COLUMNS = {"actor", "params", "messages", "changes", "error", "requested_by", "approver_roles", "decided_by",
                 "preview", "payload", "detail", "response", "state", "definition", "function_sources",
                 "registered_by", "activated_by"}
_TIME_COLUMNS = {"created_at", "decided_at", "expires_at", "next_attempt_at", "published_at", "last_replayed_at",
                 "processed_at", "registered_at", "activated_at", "updated_at", "at"}
_BOOL_COLUMNS = {"overdue"}
_HASHED = ("execution_id", "action", "object_type", "target_pk", "actor", "params", "status", "messages", "changes",
           "approval_id", "error", "created_at")

_PARAM = re.compile(r"%%|%s")
_PREFIXES = (f"{ENGINE_SCHEMA}_", f"{REGISTRY_SCHEMA}_")


class _Json(str):
    """JSON 열에 쓸 값 (이미 문자열로 바꿔 둔 것)"""


class _Cursor:
    """sqlite3 커서를 감싸 엔진 테이블의 JSON·시각 열을 Python 값으로 되돌린다"""

    def __init__(self, cur: sqlite3.Cursor):
        self._cur = cur

    @property
    def rowcount(self) -> int:
        return self._cur.rowcount

    @staticmethod
    def _decode(row: dict | None) -> dict | None:
        if row is None:
            return None
        for k, v in row.items():
            if v is None:
                continue
            if k in _JSON_COLUMNS:
                if isinstance(v, str) and v[:1] in "[{":
                    row[k] = json.loads(v)
            elif k in _TIME_COLUMNS:
                if isinstance(v, str):
                    try:
                        row[k] = datetime.fromisoformat(v)
                    except ValueError:
                        pass
            elif k in _BOOL_COLUMNS:
                row[k] = bool(v)
        return row

    def fetchone(self) -> dict | None:
        return self._decode(self._cur.fetchone())

    def fetchall(self) -> list[dict]:
        return [self._decode(r) for r in self._cur.fetchall()]


class SqliteBackend(Backend):
    dialect = "sqlite"
    sql_dialect = SQLITE
    Error = sqlite3.Error
    converts_values = True

    def __init__(self, conn: sqlite3.Connection, path: str | None = None):
        if sqlite3.sqlite_version_info < MIN_VERSION:
            raise RuntimeError(f"SQLite {'.'.join(map(str, MIN_VERSION))} 이상이 필요합니다 (RETURNING 을 씁니다). "
                               f"지금은 {sqlite3.sqlite_version} 입니다")
        self._conn = conn
        self._path = path
        self._depth = 0
        self._closed = False
        conn.isolation_level = None                      # 트랜잭션 문을 직접 보낸다
        conn.row_factory = lambda cur, row: {d[0]: v for d, v in zip(cur.description, row)}
        conn.execute("PRAGMA foreign_keys = ON")

    @classmethod
    def connect(cls, url: str, *, connect_timeout: int = 5) -> SqliteBackend:
        path = database_path(url)
        if path == ":memory:":
            # 메모리 DB 는 연결마다 새로 생기는 빈 DB 다. 엔진은 요청·명령마다 연결을 새로 여므로 쓸 수 없다.
            raise sqlite3.OperationalError(
                "sqlite:///:memory: 는 접속 URL 로 쓸 수 없습니다 — 연결할 때마다 빈 DB 가 새로 생깁니다. "
                "파일 경로를 쓰세요 (예: sqlite:///library.db)")
        if not Path(path).exists():
            raise sqlite3.OperationalError(f"SQLite 파일이 없습니다: {path}")
        conn = sqlite3.connect(path, timeout=connect_timeout, isolation_level=None, check_same_thread=False)
        conn.execute("PRAGMA journal_mode = WAL")         # 쓰는 동안에도 읽기가 막히지 않는다
        return cls(conn, path)

    # ------------------------------------------------------------------ 연결
    @property
    def raw(self) -> sqlite3.Connection:
        return self._conn

    @property
    def closed(self) -> bool:
        return self._closed

    def close(self) -> None:
        if not self._closed:
            self._conn.close()
            self._closed = True

    # ------------------------------------------------------------------ 실행
    def execute(self, query: Any, params: Any = None) -> Any:
        if isinstance(query, Composable):
            text, values = query.render(SQLITE, params)
        else:
            text, values = _PARAM.sub(lambda m: "%" if m.group(0) == "%%" else "?", query), list(params or ())
        cur = self._conn.execute(text, [v if isinstance(v, _Json) else SQLITE.adapt(v) for v in values])
        return _Cursor(cur) if any(p in text for p in _PREFIXES) else cur

    @contextmanager
    def transaction(self, force_rollback: bool = False, lock_timeout: str | None = None) -> Iterator[None]:
        if self._depth == 0:
            if lock_timeout:
                self._conn.execute(f"PRAGMA busy_timeout = {_milliseconds(lock_timeout)}")
            self._conn.execute("BEGIN IMMEDIATE")        # 처음부터 쓰기 잠금 — 다른 쓰기는 여기서 기다린다
            self._depth = 1
            try:
                yield
            except BaseException:
                self._depth = 0
                if self._conn.in_transaction:
                    self._conn.execute("ROLLBACK")
                raise
            self._depth = 0
            self._conn.execute("ROLLBACK" if force_rollback else "COMMIT")
            return
        name = f"minionto_sp{self._depth}"
        self._conn.execute(f"SAVEPOINT {name}")
        self._depth += 1
        try:
            yield
        except BaseException:
            self._depth -= 1
            if self._conn.in_transaction:
                self._conn.execute(f"ROLLBACK TO {name}")
                self._conn.execute(f"RELEASE {name}")
            raise
        self._depth -= 1
        if force_rollback:
            self._conn.execute(f"ROLLBACK TO {name}")
        self._conn.execute(f"RELEASE {name}")

    def as_string(self, query: Any) -> str:
        return query if isinstance(query, str) else query.as_string(SQLITE)

    def json(self, value: Any) -> str:
        return _Json(dumps_json(value))

    def classify(self, exc: Exception) -> tuple[bool, str]:
        """다른 쓰기가 잠금을 잡고 있어 기다리다 실패한 것(SQLITE_BUSY·LOCKED)은 일시적, 제약 위반 등은 영구적"""
        code = getattr(exc, "sqlite_errorname", None) or type(exc).__name__
        return code.startswith(("SQLITE_BUSY", "SQLITE_LOCKED")), code

    def to_python(self, prop_type: str, value: Any) -> Any:
        if value is None:
            return None
        if prop_type == "boolean":
            return bool(value)
        if prop_type == "date":
            return date.fromisoformat(value[:10]) if isinstance(value, str) else value
        if prop_type == "datetime":
            return datetime.fromisoformat(value) if isinstance(value, str) else value
        if prop_type == "decimal":
            return value if isinstance(value, Decimal) else Decimal(str(value))
        return value

    # ------------------------------------------------------------------ 이름
    def table(self, name: str) -> str:
        return f"{ENGINE_SCHEMA}_{name}"

    def registry_table(self, name: str) -> str:
        return f"{REGISTRY_SCHEMA}_{name}"

    # ------------------------------------------------------------------ 엔진 테이블
    def _script(self, ddl: str) -> None:
        """트랜잭션 안이면 그 트랜잭션에서, 아니면 따로 만든다. (executescript 는 열린 트랜잭션을 커밋해 버린다)"""
        for stmt in ddl.split(";"):
            if stmt.strip():
                self._conn.execute(stmt)

    def ensure_engine_tables(self, url: str) -> None:
        if not self.table_exists("event_deliveries"):
            self._script(ENGINE_DDL)

    def ensure_registry_tables(self) -> None:
        self._script(REGISTRY_DDL)

    def ensure_session_tables(self) -> None:
        self._script(SESSION_DDL)

    def table_exists(self, name: str) -> bool:
        return self._conn.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?",
                                  (self.table(name),)).fetchone() is not None

    # ------------------------------------------------------------------ 스키마 조회
    def _tables(self) -> list[str]:
        rows = self._conn.execute("SELECT name FROM sqlite_master WHERE type = 'table' ORDER BY name").fetchall()
        return [r["name"] for r in rows if not r["name"].startswith(("sqlite_", *_PREFIXES))]

    def _info(self, table: str) -> list[dict]:
        return self._conn.execute(f"PRAGMA table_info({SQLITE.identifier(table)})").fetchall()

    def columns(self) -> dict[str, dict[str, str]]:
        return {t: {c["name"]: (c["type"] or "").upper() for c in self._info(t)} for t in self._tables()}

    def primary_keys(self) -> dict[str, set[str]]:
        return {t: {c["name"] for c in self._info(t) if c["pk"]} for t in self._tables()}

    def property_types(self, db_type: str) -> set[str] | None:
        """선언 타입을 SQLite 의 친화성 규칙으로 읽는다. 날짜·시각·boolean 은 관례적인 이름으로 알아본다."""
        t = db_type.upper()
        if not t:
            return None
        if "BOOL" in t:
            return {"boolean"}
        if "DATETIME" in t or "TIMESTAMP" in t:
            return {"datetime"}
        if "DATE" in t:
            return {"date"}
        if "INT" in t:
            return {"integer", "boolean"}
        if "CHAR" in t or "CLOB" in t or "TEXT" in t:
            return {"string", "enum", "date", "datetime", "decimal"}
        if "BLOB" in t:
            return {"binary"}
        if "REAL" in t or "FLOA" in t or "DOUB" in t:
            return {"float", "decimal"}
        if "NUMERIC" in t or "DECIMAL" in t:
            return {"decimal", "float", "integer"}
        return None

    # ------------------------------------------------------------------ 잠금
    def for_update(self, skip_locked: bool = False) -> str:
        return ""                                        # 쓰기 트랜잭션이 하나뿐이라 행 잠금이 필요 없다

    def serialize(self, key: str) -> None:
        return None

    def set_lock_timeout(self, value: str) -> None:
        return None                                      # 잠금은 트랜잭션을 시작할 때 잡는다 — transaction(lock_timeout=…)

    # ------------------------------------------------------------------ 시각
    def now_sql(self, transaction: bool = False) -> str:
        return NOW

    def now_plus_seconds_sql(self) -> str:
        return "strftime('%Y-%m-%d %H:%M:%f', 'now', '+' || %s || ' seconds')"

    def older_than(self, column: str, age: timedelta) -> tuple[str, list[Any]]:
        cutoff = datetime.now(UTC).replace(tzinfo=None) - age
        return f"{column} < %s", [cutoff.isoformat(sep=" ", timespec="milliseconds")]

    def avg_seconds_sql(self, later: str, earlier: str) -> str:
        return f"round(avg((julianday({later}) - julianday({earlier})) * 86400.0), 1)"

    # ------------------------------------------------------------------ JSON · 목록
    def json_text(self, column: str, key: str) -> str:
        return f"json_extract({column}, '$.{key}')"

    def json_has_change(self, column: str, object_type: str, pk: str) -> tuple[str, list[Any]]:
        return (f"EXISTS (SELECT 1 FROM json_each({column}) AS c WHERE json_extract(c.value, '$.object_type') = %s "
                "AND CAST(json_extract(c.value, '$.pk') AS TEXT) = %s)", [object_type, pk])

    def json_object_not_empty(self, column: str, key: str) -> str:
        return f"json_extract({column}, '$.{key}') <> '{{}}'"

    def any_of(self, values: Sequence[Any]) -> tuple[str, list[Any]]:
        values = list(values)
        return ("IN (" + ", ".join(["%s"] * len(values)) + ")", values) if values else ("IN (NULL)", [])

    def max_prefixed_id(self, table: str, column: str, prefix: str) -> str | None:
        col = SQLITE.identifier(column)
        rows = self._conn.execute(f"SELECT {col} AS v FROM {SQLITE.identifier(table)} WHERE {col} LIKE ? ESCAPE '\\'",
                                  (prefix.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%",)).fetchall()
        wanted = re.compile(re.escape(prefix) + r"[0-9]+")
        return max((r["v"] for r in rows if isinstance(r["v"], str) and wanted.fullmatch(r["v"])), default=None)

    # ------------------------------------------------------------------ 감사 해시 사슬
    @staticmethod
    def _digest(prev: str | None, row: dict) -> str:
        """저장된 그대로의 기록 내용 + 앞 기록의 해시 → SHA-256"""
        body = json.dumps({k: row[k] for k in _HASHED}, ensure_ascii=False, sort_keys=True)
        return hashlib.sha256(((prev or "") + body).encode()).hexdigest()

    def set_row_hash(self, execution_id: str, prev_hash: str | None) -> None:
        t = self.table("action_log")
        row = self._conn.execute(f"SELECT * FROM {t} WHERE execution_id = ?", (execution_id,)).fetchone()
        self._conn.execute(f"UPDATE {t} SET prev_hash = ?, row_hash = ? WHERE execution_id = ?",
                           (prev_hash, self._digest(prev_hash, row), execution_id))

    def chain_rows(self) -> list[dict]:
        rows = self._conn.execute(
            f"SELECT * FROM {self.table('action_log')} WHERE row_hash IS NOT NULL ORDER BY seq").fetchall()
        out, before = [], None
        for r in rows:
            out.append({"seq": r["seq"], "execution_id": r["execution_id"], "action": r["action"],
                        "prev_hash": r["prev_hash"], "row_hash": r["row_hash"],
                        "recomputed": self._digest(r["prev_hash"], r), "actual_prev": before})
            before = r["row_hash"]
        return out


def database_path(url: str) -> str:
    """sqlite:///상대/경로.db · sqlite:////절대/경로.db · sqlite:///C:/경로.db"""
    if not url.lower().startswith("sqlite:///"):
        raise ValueError(f"SQLite 접속 URL 은 sqlite:/// 로 시작합니다: {url}")
    return url[len("sqlite:///"):].split("?", 1)[0] or ":memory:"


def _milliseconds(text: str) -> int:
    m = re.fullmatch(r"\s*([0-9]+(?:\.[0-9]+)?)\s*(ms|s|min)?\s*", str(text))
    if not m:
        raise ValueError(f"잠금 대기 시간 형식 오류: {text} (예: 300ms, 5s)")
    return int(float(m.group(1)) * {"ms": 1, "s": 1000, "min": 60000, None: 1}[m.group(2)])
