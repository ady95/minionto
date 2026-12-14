"""PostgreSQL 백엔드 (psycopg 3) — psycopg 를 불러오는 유일한 모듈"""

from __future__ import annotations

import json
from collections.abc import Sequence
from datetime import timedelta
from typing import Any

import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

from ..sqlbuild import POSTGRES, SQL, Composable, Identifier
from .base import ENGINE_SCHEMA, REGISTRY_SCHEMA, Backend, dumps_json

# 엔진 전용 테이블. 도메인 테이블과 섞이지 않게 별도 스키마에 둔다.
# 뒤쪽의 ALTER 문은 예전 버전이 만든 테이블을 지금 형태로 맞춘다 (여러 번 실행해도 결과가 같다).
ENGINE_DDL = f"""
CREATE SCHEMA IF NOT EXISTS {ENGINE_SCHEMA};
CREATE TABLE IF NOT EXISTS {ENGINE_SCHEMA}.action_log (
    execution_id uuid PRIMARY KEY,
    action       text NOT NULL,
    object_type  text NOT NULL,
    target_pk    text NOT NULL,
    actor        jsonb NOT NULL,
    params       jsonb NOT NULL,
    status       text NOT NULL,
    messages     jsonb NOT NULL DEFAULT '[]',
    changes      jsonb NOT NULL DEFAULT '[]',
    approval_id  uuid,
    created_at   timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE TABLE IF NOT EXISTS {ENGINE_SCHEMA}.approval_requests (
    approval_id    uuid PRIMARY KEY,
    action         text NOT NULL,
    object_type    text NOT NULL,
    target_pk      text NOT NULL,
    requested_by   jsonb NOT NULL,
    params         jsonb NOT NULL,
    approver_roles jsonb NOT NULL,
    reason         text,
    status         text NOT NULL CHECK (status IN ('pending', 'approved', 'rejected', 'expired')),
    decided_by     jsonb,
    decided_at     timestamptz,
    comment        text,
    execution_id   uuid,
    created_at     timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE TABLE IF NOT EXISTS {ENGINE_SCHEMA}.outbox (
    event_id     bigserial PRIMARY KEY,
    event_type   text NOT NULL,
    execution_id uuid NOT NULL,
    object_type  text NOT NULL,
    target_pk    text NOT NULL,
    payload      jsonb NOT NULL,
    created_at   timestamptz NOT NULL DEFAULT clock_timestamp(),
    published_at timestamptz
);
-- 상태 전이 기록: 객체별 상태 이력
CREATE TABLE IF NOT EXISTS {ENGINE_SCHEMA}.state_transitions (
    transition_id bigserial PRIMARY KEY,
    execution_id  uuid NOT NULL,
    action        text NOT NULL,
    object_type   text NOT NULL,
    target_pk     text NOT NULL,
    property      text NOT NULL,
    from_state    text,
    to_state      text NOT NULL,
    actor         jsonb NOT NULL,
    created_at    timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE INDEX IF NOT EXISTS state_transitions_object
    ON {ENGINE_SCHEMA}.state_transitions (object_type, target_pk);
-- 정책 판단 기록: 거부, 그리고 audit_reads 에 적은 실행자의 조회
CREATE TABLE IF NOT EXISTS {ENGINE_SCHEMA}.policy_decisions (
    decision_id  bigserial PRIMARY KEY,
    actor        jsonb NOT NULL,
    decision     text NOT NULL CHECK (decision IN ('allow', 'deny')),
    kind         text NOT NULL,
    object_type  text,
    target_pk    text,
    policy       text,
    detail       jsonb NOT NULL DEFAULT '{{}}',
    created_at   timestamptz NOT NULL DEFAULT clock_timestamp()
);
-- 멱등 키: 같은 실행자가 같은 키로 보낸 요청은 한 번만 실행하고, 다시 오면 저장한 응답을 돌려준다
CREATE TABLE IF NOT EXISTS {ENGINE_SCHEMA}.idempotency_keys (
    actor_id         text NOT NULL,
    key              text NOT NULL,
    request_hash     text NOT NULL,
    action           text NOT NULL,
    target_pk        text NOT NULL,
    execution_id     uuid NOT NULL,
    response         jsonb,
    replays          integer NOT NULL DEFAULT 0,
    created_at       timestamptz NOT NULL DEFAULT clock_timestamp(),
    last_replayed_at timestamptz,
    PRIMARY KEY (actor_id, key)
);
-- 실패 분류
ALTER TABLE {ENGINE_SCHEMA}.action_log ADD COLUMN IF NOT EXISTS error jsonb;
-- 아웃박스 발송 상태: pending → published | dead, 재시도 횟수·다음 시도 시각·마지막 오류
ALTER TABLE {ENGINE_SCHEMA}.outbox ADD COLUMN IF NOT EXISTS status text NOT NULL DEFAULT 'pending';
ALTER TABLE {ENGINE_SCHEMA}.outbox ADD COLUMN IF NOT EXISTS attempts integer NOT NULL DEFAULT 0;
ALTER TABLE {ENGINE_SCHEMA}.outbox ADD COLUMN IF NOT EXISTS next_attempt_at timestamptz NOT NULL DEFAULT clock_timestamp();
ALTER TABLE {ENGINE_SCHEMA}.outbox ADD COLUMN IF NOT EXISTS last_error text;
CREATE INDEX IF NOT EXISTS outbox_pending ON {ENGINE_SCHEMA}.outbox (next_attempt_at) WHERE status = 'pending';
-- 감사 로그: 기록 순서(seq)와 해시 체인 — 기록을 지우거나 고치면 체인이 끊긴다
ALTER TABLE {ENGINE_SCHEMA}.action_log ADD COLUMN IF NOT EXISTS seq bigserial;
ALTER TABLE {ENGINE_SCHEMA}.action_log ADD COLUMN IF NOT EXISTS prev_hash text;
ALTER TABLE {ENGINE_SCHEMA}.action_log ADD COLUMN IF NOT EXISTS row_hash text;
CREATE INDEX IF NOT EXISTS action_log_seq ON {ENGINE_SCHEMA}.action_log (seq);
CREATE INDEX IF NOT EXISTS action_log_changes ON {ENGINE_SCHEMA}.action_log USING gin (changes jsonb_path_ops);
CREATE OR REPLACE FUNCTION {ENGINE_SCHEMA}.log_digest(prev text, r {ENGINE_SCHEMA}.action_log) RETURNS text
LANGUAGE sql IMMUTABLE AS $$
  SELECT encode(sha256(convert_to(coalesce(prev, '') || jsonb_build_object(
      'execution_id', r.execution_id, 'action', r.action, 'object_type', r.object_type, 'target_pk', r.target_pk,
      'actor', r.actor, 'params', r.params, 'status', r.status, 'messages', r.messages, 'changes', r.changes,
      'approval_id', r.approval_id, 'error', r.error, 'created_at', extract(epoch FROM r.created_at))::text,
      'UTF8')), 'hex')
$$;
-- 이벤트 구독: 구독자마다 어느 이벤트를 어떻게 처리했는지
CREATE TABLE IF NOT EXISTS {ENGINE_SCHEMA}.event_deliveries (
    subscriber   text NOT NULL,
    event_id     bigint NOT NULL,
    status       text NOT NULL CHECK (status IN ('done', 'skipped')),
    result       text,
    execution_id uuid,
    detail       text,
    processed_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    PRIMARY KEY (subscriber, event_id)
);
-- 승인 워크플로: 기한과 변경 미리보기
ALTER TABLE {ENGINE_SCHEMA}.approval_requests ADD COLUMN IF NOT EXISTS expires_at timestamptz;
ALTER TABLE {ENGINE_SCHEMA}.approval_requests ADD COLUMN IF NOT EXISTS preview jsonb NOT NULL DEFAULT '[]';
-- 이전 버전에서 만든 테이블도 같은 기본값을 쓰도록
ALTER TABLE {ENGINE_SCHEMA}.action_log        ALTER COLUMN created_at SET DEFAULT clock_timestamp();
ALTER TABLE {ENGINE_SCHEMA}.approval_requests ALTER COLUMN created_at SET DEFAULT clock_timestamp();
ALTER TABLE {ENGINE_SCHEMA}.outbox            ALTER COLUMN created_at SET DEFAULT clock_timestamp();
"""

SESSION_DDL = f"""CREATE SCHEMA IF NOT EXISTS {ENGINE_SCHEMA};
CREATE TABLE IF NOT EXISTS {ENGINE_SCHEMA}.agent_sessions (
    session_key text PRIMARY KEY,
    actor       jsonb NOT NULL,
    state       jsonb NOT NULL,
    created_at  timestamptz NOT NULL DEFAULT now(),
    updated_at  timestamptz NOT NULL DEFAULT now()
)"""

REGISTRY_DDL = f"""
CREATE SCHEMA IF NOT EXISTS {REGISTRY_SCHEMA};
CREATE TABLE IF NOT EXISTS {REGISTRY_SCHEMA}.ontology_versions (
    name             text        NOT NULL,
    version          text        NOT NULL,
    status           text        NOT NULL CHECK (status IN ('draft', 'active', 'retired')),
    checksum         text        NOT NULL,
    source_yaml      text        NOT NULL,
    definition       jsonb       NOT NULL,
    function_sources jsonb       NOT NULL DEFAULT '{{}}',
    registered_by    jsonb       NOT NULL,
    registered_at    timestamptz NOT NULL DEFAULT now(),
    activated_by     jsonb,
    activated_at     timestamptz,
    notes            text,
    PRIMARY KEY (name, version)
);
-- 온톨로지마다 활성 버전은 하나뿐
CREATE UNIQUE INDEX IF NOT EXISTS ontology_versions_one_active
    ON {REGISTRY_SCHEMA}.ontology_versions (name) WHERE status = 'active';
"""


class PostgresBackend(Backend):
    dialect = "postgres"
    sql_dialect = POSTGRES
    Error = psycopg.Error

    def __init__(self, conn: psycopg.Connection):
        self._conn = conn

    @classmethod
    def connect(cls, url: str, *, connect_timeout: int = 5) -> PostgresBackend:
        return cls(psycopg.connect(_url(url), autocommit=True, row_factory=dict_row, connect_timeout=connect_timeout))

    # ------------------------------------------------------------------ 연결
    @property
    def raw(self) -> psycopg.Connection:
        return self._conn

    @property
    def closed(self) -> bool:
        return self._conn.closed

    def close(self) -> None:
        self._conn.close()

    # ------------------------------------------------------------------ 실행
    def execute(self, query: Any, params: Any = None) -> psycopg.Cursor:
        if isinstance(query, Composable):
            query = query.as_string(POSTGRES)
        return self._conn.execute(query, params)

    def transaction(self, force_rollback: bool = False, lock_timeout: str | None = None):
        return self._conn.transaction(force_rollback=force_rollback)      # 잠금 대기는 set_lock_timeout 으로

    def as_string(self, query: Any) -> str:
        return query if isinstance(query, str) else query.as_string(POSTGRES)

    def json(self, value: Any) -> Jsonb:
        return Jsonb(value, dumps=dumps_json)

    def classify(self, exc: Exception) -> tuple[bool, str]:
        """잠금 시간 초과·교착 상태·직렬화 실패·연결 끊김은 일시적, 제약 위반 등은 영구적"""
        code = getattr(exc, "sqlstate", None) or type(exc).__name__
        return isinstance(exc, psycopg.OperationalError), code

    # ------------------------------------------------------------------ 이름
    def table(self, name: str) -> str:
        return f"{ENGINE_SCHEMA}.{name}"

    def registry_table(self, name: str) -> str:
        return f"{REGISTRY_SCHEMA}.{name}"

    # ------------------------------------------------------------------ 엔진 테이블
    def ensure_engine_tables(self, url: str) -> None:
        with psycopg.connect(_url(url), autocommit=True) as ddl:
            current = ddl.execute(
                f"""SELECT to_regclass('{ENGINE_SCHEMA}.event_deliveries') IS NOT NULL AND EXISTS (
                        SELECT 1 FROM information_schema.columns WHERE table_schema = '{ENGINE_SCHEMA}'
                        AND table_name = 'action_log' AND column_name = 'row_hash')""").fetchone()[0]
            if not current:
                ddl.execute("SET lock_timeout = '10s'")
                ddl.execute(ENGINE_DDL)

    def ensure_registry_tables(self) -> None:
        self._conn.execute(REGISTRY_DDL)

    # ------------------------------------------------------------------ 스키마 조회
    def columns(self) -> dict[str, dict[str, str]]:
        rows = self._conn.execute("""
            SELECT table_name, column_name, data_type
            FROM information_schema.columns
            WHERE table_schema = 'public'
        """).fetchall()
        tables: dict[str, dict[str, str]] = {}
        for r in rows:
            tables.setdefault(r["table_name"], {})[r["column_name"]] = r["data_type"]
        return tables

    def primary_keys(self) -> dict[str, set[str]]:
        rows = self._conn.execute("""
            SELECT tc.table_name, kcu.column_name
            FROM information_schema.table_constraints tc
            JOIN information_schema.key_column_usage kcu
              ON tc.constraint_name = kcu.constraint_name AND tc.table_schema = kcu.table_schema
            WHERE tc.constraint_type = 'PRIMARY KEY' AND tc.table_schema = 'public'
        """).fetchall()
        pks: dict[str, set[str]] = {}
        for r in rows:
            pks.setdefault(r["table_name"], set()).add(r["column_name"])
        return pks

    def table_exists(self, name: str) -> bool:
        return self.execute("SELECT to_regclass(%s) IS NOT NULL AS ok", (self.table(name),)).fetchone()["ok"]

    def ensure_session_tables(self) -> None:
        for stmt in SESSION_DDL.split(";"):
            self.execute(stmt)

    # ------------------------------------------------------------------ 잠금
    def for_update(self, skip_locked: bool = False) -> str:
        return " FOR UPDATE SKIP LOCKED" if skip_locked else " FOR UPDATE"

    def serialize(self, key: str) -> None:
        self.execute("SELECT pg_advisory_xact_lock(hashtext(%s))", (key,))

    def set_lock_timeout(self, value: str) -> None:
        self.execute("SELECT set_config('lock_timeout', %s, true)", (value,))

    # ------------------------------------------------------------------ 시각
    def now_sql(self, transaction: bool = False) -> str:
        return "now()" if transaction else "clock_timestamp()"

    def now_plus_seconds_sql(self) -> str:
        return "clock_timestamp() + make_interval(secs => %s)"

    def older_than(self, column: str, age: timedelta) -> tuple[str, list[Any]]:
        return f"{column} < now() - %s::interval", [age]

    def avg_seconds_sql(self, later: str, earlier: str) -> str:
        return f"round(avg(extract(epoch FROM {later} - {earlier}))::numeric, 1)"

    # ------------------------------------------------------------------ JSON · 목록
    def json_text(self, column: str, key: str) -> str:
        return f"{column}->>'{key}'"

    def json_has_change(self, column: str, object_type: str, pk: str) -> tuple[str, list[Any]]:
        probe = json.dumps([{"object_type": object_type, "pk": pk}], ensure_ascii=False)
        return f"{column} @> %s::jsonb", [probe]

    def json_object_not_empty(self, column: str, key: str) -> str:
        return f"{column}->'{key}' <> '{{}}'::jsonb"

    def any_of(self, values: Sequence[Any]) -> tuple[str, list[Any]]:
        return "= ANY(%s)", [list(values)]

    def max_prefixed_id(self, table: str, column: str, prefix: str) -> str | None:
        row = self.execute(
            SQL("SELECT max({c}) AS m FROM {t} WHERE {c} ~ %s").format(c=Identifier(column), t=Identifier(table)),
            (f"^{prefix}[0-9]+$",)).fetchone()
        return row["m"]

    # ------------------------------------------------------------------ 감사 해시 사슬
    def set_row_hash(self, execution_id: str, prev_hash: str | None) -> None:
        t = self.table("action_log")
        self.execute(
            f"""UPDATE {t} l SET prev_hash = %s, row_hash = {self.table('log_digest')}(%s, l)
                WHERE execution_id = %s""", (prev_hash, prev_hash, execution_id))

    def chain_rows(self) -> list[dict]:
        return self.execute(f"""SELECT seq, execution_id, action, prev_hash, row_hash,
                                  {self.table('log_digest')}(prev_hash, l) AS recomputed,
                                  lag(row_hash) OVER (ORDER BY seq) AS actual_prev
                           FROM {self.table('action_log')} l WHERE row_hash IS NOT NULL ORDER BY seq""").fetchall()

    # ------------------------------------------------------------------ 스키마 대조
    def property_types(self, db_type: str) -> set[str] | None:
        return PG_TYPES.get(db_type)


# information_schema 의 data_type → 대응할 수 있는 온톨로지 속성 타입
PG_TYPES = {
    "character varying": {"string", "enum"},
    "character": {"string", "enum"},
    "text": {"string", "enum"},
    "smallint": {"integer"},
    "integer": {"integer"},
    "bigint": {"integer"},
    "real": {"float", "decimal"},
    "double precision": {"float", "decimal"},
    "numeric": {"decimal", "float", "integer"},
    "boolean": {"boolean"},
    "date": {"date"},
    "timestamp without time zone": {"datetime"},
    "timestamp with time zone": {"datetime"},
    "bytea": {"binary"},
}


def _url(url: str) -> str:
    return url.replace("postgresql+psycopg://", "postgresql://")
