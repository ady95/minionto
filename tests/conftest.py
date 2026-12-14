"""DB 테스트 공통 준비

DB 를 쓰는 테스트는 백엔드를 인자로 받아 백엔드마다 한 번씩 돈다.

- sqlite: 항상 돈다. 테스트마다 임시 폴더에 DB 파일을 새로 만든다.
- postgres: 접속 정보가 있을 때만 돈다.

    MINIONTO_TEST_PG_URL=postgresql://user:pw@host:5432/postgres uv run pytest

  이 URL 의 DB 자체는 건드리지 않는다. 같은 서버에 임시 DB(minionto_test_…)를 만들어 쓰고 끝나면 지운다.
  그래서 이 계정에는 CREATE DATABASE 권한이 필요하다.

테스트마다 임시 DB 를 처음 상태(examples/library/schema.sql)로 되돌린다. 바깥 트랜잭션으로 감싸 롤백하는
방식은 쓰지 않는다 — 실제로 커밋된 상태에서 여러 연결이 어떻게 보이는지도 확인해야 하기 때문이다.
"""

from __future__ import annotations

import os
import uuid
from pathlib import Path

import pytest

from minionto import OntologyClient

ROOT = Path(__file__).resolve().parent.parent
LIBRARY = ROOT / "examples" / "library" / "ontology.yaml"
SCHEMA_SQL = ROOT / "examples" / "library" / "schema.sql"
SCHEMA_SQLITE = ROOT / "examples" / "library" / "schema.sqlite.sql"
TODAY = "2027-01-18"                     # 예제 데이터의 기준일 (연체 여부가 이 날짜로 정해진다)

LIBRARIAN = {"id": "U001", "role": "사서", "type": "human"}
LIBRARIAN2 = {"id": "U002", "role": "사서", "type": "human"}
MEMBER = {"id": "M001", "role": "회원", "type": "human"}
AI = {"id": "agent-01", "role": "AI비서", "type": "agent"}
SYSTEM = {"id": "worker", "role": "시스템", "type": "system"}

PG_URL = os.environ.get("MINIONTO_TEST_PG_URL", "").replace("postgresql+psycopg://", "postgresql://")
BACKENDS = ["sqlite"] + (["postgres"] if PG_URL else [])


def pytest_generate_tests(metafunc):
    if "backend" in metafunc.fixturenames:
        metafunc.parametrize("backend", BACKENDS, scope="session")


@pytest.fixture(scope="session")
def _pg_database():
    """임시 DB 를 만들고 그 URL 을 준다. 세션이 끝나면 지운다."""
    import psycopg

    name = f"minionto_test_{uuid.uuid4().hex[:10]}"
    base = PG_URL.rsplit("/", 1)[0]
    with psycopg.connect(PG_URL, autocommit=True) as admin:
        admin.execute(f'CREATE DATABASE "{name}"')
    try:
        yield f"{base}/{name}"
    finally:
        with psycopg.connect(PG_URL, autocommit=True) as admin:
            admin.execute(f'DROP DATABASE IF EXISTS "{name}" WITH (FORCE)')


def _reset_postgres(url: str) -> None:
    import psycopg

    with psycopg.connect(url, autocommit=True) as conn:
        conn.execute("DROP SCHEMA IF EXISTS minionto CASCADE")
        conn.execute("DROP SCHEMA IF EXISTS minionto_registry CASCADE")
        conn.execute("DROP SCHEMA public CASCADE")
        conn.execute("CREATE SCHEMA public")
        conn.execute(SCHEMA_SQL.read_text(encoding="utf-8"))


def _create_sqlite(path: Path) -> str:
    import sqlite3

    conn = sqlite3.connect(path)
    conn.executescript(SCHEMA_SQLITE.read_text(encoding="utf-8"))
    conn.close()
    return f"sqlite:///{path.as_posix()}"


@pytest.fixture
def db_url(backend, request, monkeypatch, tmp_path) -> str:
    """처음 상태로 되돌린 예제 DB 의 접속 URL"""
    if backend == "postgres":
        url = request.getfixturevalue("_pg_database")
        _reset_postgres(url)
    elif backend == "sqlite":
        url = _create_sqlite(tmp_path / "library.db")
    else:                                                   # pragma: no cover — 새 백엔드를 붙일 자리
        raise NotImplementedError(backend)
    monkeypatch.setenv("LIBRARY_DATABASE_URL", url)
    monkeypatch.setenv("MINIONTO_TOKEN_SECRET", "test-secret-" + "x" * 32)
    return url


@pytest.fixture
def connect(db_url):
    """같은 DB 에 연결을 여러 개 열 때 쓴다: c1, c2 = connect(), connect()"""
    opened: list[OntologyClient] = []

    def _connect(path=LIBRARY, **kw) -> OntologyClient:
        kw.setdefault("today", TODAY)
        c = OntologyClient.open(path, db_url, **kw)
        opened.append(c)
        return c

    yield _connect
    for c in opened:
        c.close()


@pytest.fixture
def onto(connect) -> OntologyClient:
    return connect()


def scalar(client: OntologyClient, query: str, *args):
    return next(iter(client.db.execute(query, args).fetchone().values()))


# ---------------------------------------------------------------- 백엔드마다 달라지는 것
# 테스트가 엔진 테이블을 직접 들여다보거나 건드릴 때는 아래 도구만 쓴다. 새 백엔드는 여기만 채우면 된다.
LOCK_TIMEOUT_CODE = {"postgres": "55P03", "sqlite": "SQLITE_BUSY"}
CHECK_VIOLATION_CODE = {"postgres": "23514", "sqlite": "SQLITE_CONSTRAINT_CHECK"}


def engine_table(client: OntologyClient, name: str) -> str:
    """엔진 전용 테이블의 SQL 이름 (PostgreSQL: minionto.이름, SQLite: minionto_이름)"""
    return client.db.table(name)


def engine_rows(client: OntologyClient, name: str, order: str = "1") -> list[dict]:
    client.actions.ensure_tables()
    return client.db.execute(f"SELECT * FROM {engine_table(client, name)} ORDER BY {order}").fetchall()


def execute(client: OntologyClient, query: str, *args) -> int:
    """엔진을 거치지 않는 직접 변경 (엔진 밖 변경·기록 변조를 흉내 낼 때). {표이름} 은 엔진 테이블로 바뀐다"""
    import re
    query = re.sub(r"\{(\w+)\}", lambda m: engine_table(client, m.group(1)), query)
    return client.db.execute(query, args).rowcount


@pytest.fixture
def variant(tmp_path, connect):
    """예제 정의를 조금 바꾼 온톨로지로 연결한다: client = variant(lambda raw: raw["actions"].update(...))"""
    import shutil

    import yaml

    def _variant(mutate, **kw) -> OntologyClient:
        raw = yaml.safe_load(LIBRARY.read_text(encoding="utf-8"))
        mutate(raw)
        folder = tmp_path / f"v{len(list(tmp_path.iterdir()))}"
        folder.mkdir()
        (folder / "ontology.yaml").write_text(yaml.safe_dump(raw, allow_unicode=True, sort_keys=False), encoding="utf-8")
        shutil.copy(LIBRARY.parent / "functions.py", folder / "functions.py")
        return connect(folder / "ontology.yaml", **kw)

    return _variant
