"""Backend — 엔진이 DB 에 기대하는 것을 모아 둔 경계

엔진 모듈(조회·Action·아웃박스·감사 …)은 드라이버를 직접 부르지 않고 이 인터페이스만 쓴다.
DB 마다 달라지는 것(연결, 트랜잭션, 엔진 테이블의 이름)은 구현 쪽에서 정한다.

    db = client.db
    with db.transaction():
        db.execute(f"UPDATE {db.table('outbox')} SET status = %s WHERE event_id = %s", ("dead", 7))

드라이버의 원래 연결이 필요하면 db.raw 를 쓴다 (client.conn 과 같다).
"""

from __future__ import annotations

import json
import uuid
from abc import ABC, abstractmethod
from contextlib import AbstractContextManager
from collections.abc import Sequence
from datetime import date, datetime, timedelta
from decimal import Decimal
from typing import Any

from ..sqlbuild import Dialect

ENGINE_SCHEMA = "minionto"                  # 엔진 테이블의 스키마 (스키마가 없는 DB 에서는 이름 앞에 붙는 말)
REGISTRY_SCHEMA = "minionto_registry"


def dumps_json(value: Any) -> str:
    """엔진이 JSON 열에 쓰는 형태: 한글 그대로, 날짜·금액·UUID 는 문자열로, 객체는 기본키로"""
    def default(v: Any) -> Any:
        if isinstance(v, (date, datetime, Decimal, uuid.UUID)):
            return str(v)
        if hasattr(v, "pk") and hasattr(v, "object_type"):     # OntoObject → 기본키
            return v.pk
        raise TypeError(type(v).__name__)
    return json.dumps(value, ensure_ascii=False, default=default)


class Backend(ABC):
    dialect: str = ""                       # "postgres" …
    sql_dialect: Dialect                    # 값·이름의 인용 규칙
    Error: type[Exception] | tuple[type[Exception], ...] = Exception     # 드라이버의 DB 오류
    converts_values = False                 # 읽은 값을 속성 타입에 맞게 바꿔야 하는가 (타입이 적은 DB)

    # ------------------------------------------------------------------ 연결
    @property
    @abstractmethod
    def raw(self) -> Any:
        """드라이버의 원래 연결"""

    @property
    @abstractmethod
    def closed(self) -> bool: ...

    @abstractmethod
    def close(self) -> None: ...

    def __enter__(self) -> Backend:
        return self

    def __exit__(self, *exc) -> None:
        self.close()

    # ------------------------------------------------------------------ 실행
    @abstractmethod
    def execute(self, query: Any, params: Any = None) -> Any:
        """SQL 을 실행하고 커서를 돌려준다 (fetchone · fetchall · rowcount). 행은 dict 다."""

    @abstractmethod
    def transaction(self, force_rollback: bool = False, lock_timeout: str | None = None) -> AbstractContextManager:
        """트랜잭션. 겹쳐 쓰면 안쪽은 저장점이 된다. force_rollback 이면 끝에서 항상 되돌린다.
        lock_timeout: 트랜잭션을 시작하면서 잠금을 잡는 DB 가 그 잠금을 기다릴 시간"""

    def to_python(self, prop_type: str, value: Any) -> Any:
        """DB 에서 읽은 값을 온톨로지 속성 타입의 Python 값으로 (converts_values 인 백엔드만 바꾼다)"""
        return value

    @abstractmethod
    def as_string(self, query: Any) -> str:
        """조립한 SQL 을 사람이 읽는 문자열로 (값을 인용해 넣은 형태)"""

    @abstractmethod
    def json(self, value: Any) -> Any:
        """JSON 열에 쓸 값으로 감싼다 (execute 의 파라미터로 넘긴다)"""

    @abstractmethod
    def classify(self, exc: Exception) -> tuple[bool, str]:
        """실행 중 오류의 분류: (다시 시도하면 될 수 있는가, 오류 코드)"""

    # ------------------------------------------------------------------ 이름
    @abstractmethod
    def table(self, name: str) -> str:
        """엔진 전용 테이블(action_log · outbox …)의 SQL 이름"""

    @abstractmethod
    def registry_table(self, name: str) -> str:
        """Registry 테이블(ontology_versions)의 SQL 이름"""

    # ------------------------------------------------------------------ 엔진 테이블
    @abstractmethod
    def ensure_engine_tables(self, url: str) -> None:
        """엔진 전용 테이블을 만든다. 롤백할 트랜잭션 안에서 불려도 남도록 별도의 짧은 연결에서 만든다.
        최신 테이블이 이미 있으면 아무것도 하지 않는다."""

    @abstractmethod
    def ensure_registry_tables(self) -> None: ...

    # ------------------------------------------------------------------ 스키마 조회
    @abstractmethod
    def columns(self) -> dict[str, dict[str, str]]:
        """도메인 테이블의 {테이블: {컬럼: DB 타입}}"""

    @abstractmethod
    def primary_keys(self) -> dict[str, set[str]]:
        """{테이블: 기본키 컬럼들}"""

    @abstractmethod
    def table_exists(self, name: str) -> bool:
        """엔진 테이블이 있는가"""

    @abstractmethod
    def ensure_session_tables(self) -> None:
        """에이전트 세션 저장소(agent_sessions) 테이블"""

    # ------------------------------------------------------------------ 잠금
    @abstractmethod
    def for_update(self, skip_locked: bool = False) -> str:
        """읽은 행을 트랜잭션이 끝날 때까지 잠그는 절 (SELECT 끝에 붙인다). 필요 없는 DB 는 빈 문자열"""

    @abstractmethod
    def serialize(self, key: str) -> None:
        """같은 key 를 쓰는 트랜잭션을 한 줄로 세운다 (트랜잭션이 끝날 때까지). 채번·감사 사슬에 쓴다"""

    @abstractmethod
    def set_lock_timeout(self, value: str) -> None:
        """이 트랜잭션에서 잠금을 기다릴 최대 시간 ('300ms' · '5s')"""

    # ------------------------------------------------------------------ 시각
    @abstractmethod
    def now_sql(self, transaction: bool = False) -> str:
        """지금 시각의 SQL 식. transaction=True 면 트랜잭션 시작 시각"""

    @abstractmethod
    def now_plus_seconds_sql(self) -> str:
        """지금부터 N 초 뒤 — N 은 자리표시자(%s) 하나"""

    @abstractmethod
    def older_than(self, column: str, age: timedelta) -> tuple[str, list[Any]]:
        """column 이 지금보다 age 이상 오래되었는가 → (조건 SQL, 파라미터)"""

    @abstractmethod
    def avg_seconds_sql(self, later: str, earlier: str) -> str:
        """두 시각 열의 차이(초)의 평균, 소수 한 자리"""

    # ------------------------------------------------------------------ JSON · 목록
    @abstractmethod
    def json_text(self, column: str, key: str) -> str:
        """JSON 열에서 key 의 값을 문자열로 꺼내는 식"""

    @abstractmethod
    def json_has_change(self, column: str, object_type: str, pk: str) -> tuple[str, list[Any]]:
        """변경 목록(JSON 배열)에 이 객체의 변경이 들어 있는가 → (조건 SQL, 파라미터)"""

    @abstractmethod
    def json_object_not_empty(self, column: str, key: str) -> str:
        """JSON 열의 key 가 빈 객체({})가 아닌가"""

    @abstractmethod
    def any_of(self, values: Sequence[Any]) -> tuple[str, list[Any]]:
        """'값이 목록 안에 있다'의 오른쪽 부분 → (SQL, 파라미터). 예: f"event_type {rhs}" """

    @abstractmethod
    def max_prefixed_id(self, table: str, column: str, prefix: str) -> str | None:
        """접두사 + 숫자 형태의 키 가운데 가장 큰 것 (채번용)"""

    # ------------------------------------------------------------------ 감사 해시 사슬
    @abstractmethod
    def set_row_hash(self, execution_id: str, prev_hash: str | None) -> None:
        """실행 기록 하나에 앞 기록의 해시(prev_hash)와, 그것과 기록 내용으로 만든 해시(row_hash)를 적는다"""

    @abstractmethod
    def chain_rows(self) -> list[dict]:
        """사슬 점검용: seq 순서의 {seq, execution_id, action, prev_hash, row_hash, recomputed, actual_prev}"""

    # ------------------------------------------------------------------ 스키마 대조
    @abstractmethod
    def property_types(self, db_type: str) -> set[str] | None:
        """DB 의 컬럼 타입에 대응할 수 있는 온톨로지 속성 타입들. 알 수 없는 타입이면 None"""
