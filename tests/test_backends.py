"""백엔드 경계: 스키마 대조 · 서버가 쓰는 "요청마다 새 연결" 경로 · 두 백엔드가 같은 답을 내는지 · SQLite 의 제약"""

from __future__ import annotations

import sqlite3
from decimal import Decimal

import pytest
from conftest import LIBRARIAN, LIBRARY, PG_URL, TODAY, _create_sqlite, _reset_postgres, engine_rows, execute

from minionto import Ontology, OntologyClient, load
from minionto.backends import BackendError, connect as connect_backend
from minionto.db import check_database, count_rows
from minionto.sqlbuild import SQLITE

needs_postgres = pytest.mark.skipif(not PG_URL, reason="MINIONTO_TEST_PG_URL 이 없습니다")


# ---------------------------------------------------------------- 스키마 대조
def test_example_schema_matches_the_ontology(db_url):
    report = check_database(load(LIBRARY), db_url)
    assert report.errors == [] and report.warnings == []
    assert count_rows(load(LIBRARY), db_url)["Book"] == 8


def test_schema_check_reports_what_is_missing(db_url, onto):
    execute(onto, "ALTER TABLE books DROP COLUMN needs_repair")
    execute(onto, "DROP TABLE notices")
    onto.close()
    found = " / ".join(str(e) for e in check_database(load(LIBRARY), db_url).errors)
    assert "books.needs_repair" in found and "'notices'" in found


def test_unknown_url_scheme_is_refused():
    with pytest.raises(BackendError, match="지원하지 않는"):
        connect_backend("mysql://localhost/library")


# ---------------------------------------------------------------- 요청마다 새 연결
def test_api_opens_a_connection_per_request(db_url, connect):
    pytest.importorskip("fastapi")
    pytest.importorskip("httpx")
    from fastapi.testclient import TestClient

    from minionto.api import Served, create_app

    api = TestClient(create_app([Served.from_file(LIBRARY)], api_keys={"k": LIBRARIAN}, today=TODAY))
    head = {"Authorization": "Bearer k"}
    base = "/v1/ontologies/library"
    assert api.get(f"{base}/objects/Book/B002", headers=head).json()["properties"]["status"] == "대출가능"
    r = api.post(f"{base}/actions/lend_book/apply", headers=head, json={"target": "B002", "params": {"member": "M001"}})
    assert r.status_code == 200, r.text
    assert api.get(f"{base}/objects/Book/B002", headers=head).json()["properties"]["status"] == "대출중"
    other = connect()                                       # 다른 연결에서도 커밋된 결과가 보인다
    assert other.get("Book", "B002")["status"] == "대출중"
    assert [r["action"] for r in engine_rows(other, "action_log")] == ["lend_book"]


def test_mcp_server_opens_its_own_connections(db_url, connect):
    pytest.importorskip("mcp")
    pytest.importorskip("jwt")
    from minionto.mcp_server import MiniOntoMCP

    server = MiniOntoMCP(LIBRARY, today=TODAY)
    assert server.name == "library"
    assert connect().db.table_exists("agent_sessions")


# ---------------------------------------------------------------- SQLite 의 제약
def test_memory_database_is_refused():
    with pytest.raises(sqlite3.OperationalError, match="파일 경로"):
        connect_backend("sqlite:///:memory:")
    with pytest.raises(sqlite3.OperationalError, match="파일이 없습니다"):
        connect_backend("sqlite:///no/such/file.db")


def test_sqlite_decimal_precision(tmp_path):
    """SQLite 에는 decimal 타입이 없다 — 유효 숫자 15자리까지는 그대로 돌아오고, 그보다 길면 정밀도를 잃는다"""
    url = _create_sqlite(tmp_path / "library.db")
    with OntologyClient.open(LIBRARY, url, today=TODAY) as c:
        def stored(value: Decimal) -> Decimal:
            c.db.execute("UPDATE books SET price = %s WHERE book_id = 'B001'", [value])
            return c.get("Book", "B001")["price"]

        for exact in ("0.10", "35000.00", "0.01", "99999999.99", "1234567890123.45"):
            assert stored(Decimal(exact)) == Decimal(exact)
        assert isinstance(stored(Decimal("0.10")), Decimal)
        assert stored(Decimal("0.1")) + stored(Decimal("0.2")) == Decimal("0.3")     # 읽은 값끼리는 Decimal 연산
        assert stored(Decimal("12345678901234567.89")) != Decimal("12345678901234567.89")
        assert SQLITE.adapt(Decimal("NaN")) is None


# ---------------------------------------------------------------- 두 백엔드 비교
QUERIES = {
    "모든 도서": lambda c: c.objects("Book"),
    "대출 가능": lambda c: c.objects("Book").where({"field": "status", "op": "eq", "value": "대출가능"}),
    "희귀본 아님": lambda c: c.objects("Book").where({"field": "rare", "op": "ne", "value": True}),
    "수리 여부 모름": lambda c: c.objects("Book").where({"field": "needs_repair", "op": "is_null"}),
    "비싼 책": lambda c: c.objects("Book").where({"field": "price", "op": "gte", "value": 30000}),
    "반납 전 대출": lambda c: c.objects("Loan").where({"field": "returned_at", "op": "is_null"}),
    "연체": lambda c: c.objects("Loan").where({"all": [{"field": "returned_at", "op": "is_null"},
                                                     {"field": "due_date", "op": "lt", "value": "$today"}]}),
    "회원의 책": lambda c: c.objects("Member").where({"field": "member_id", "op": "eq", "value": "M001"})
                          .pivot("loans").pivot("book"),
    "대출 중인 회원": lambda c: c.objects("Member").where(
        {"some": {"link": "loans", "where": {"field": "returned_at", "op": "is_null"}}}),
    "대출 없는 회원": lambda c: c.objects("Member").where({"none": {"link": "loans"}}),
    "주제어의 책": lambda c: c.objects("Tag").pivot("books"),
    "등급순": lambda c: c.objects("Member").order_by("grade", "-member_id"),
    "둘째 쪽": lambda c: c.objects("Book").order_by("-price", "book_id").limit(3).offset(2),
}


@needs_postgres
def test_both_backends_return_the_same_objects(tmp_path, request):
    pg_url = request.getfixturevalue("_pg_database")
    _reset_postgres(pg_url)
    lite_url = _create_sqlite(tmp_path / "library.db")
    with OntologyClient.open(LIBRARY, pg_url, today=TODAY) as pg, OntologyClient.open(LIBRARY, lite_url, today=TODAY) as lite:
        for name, build in QUERIES.items():
            ordered = bool(build(pg).order)
            a = [(o.pk, o.properties) for o in build(pg).all()]
            b = [(o.pk, o.properties) for o in build(lite).all()]
            if not ordered:
                a, b = sorted(a, key=lambda x: x[0]), sorted(b, key=lambda x: x[0])
            assert a == b, name
            assert build(pg).count() == build(lite).count(), name
        for client in (pg, lite):                           # 같은 Action 을 거친 뒤에도 같다
            assert client.actions.apply("lend_book", "B002", params={"member": "M001"}, actor=LIBRARIAN).status == "completed"
            assert client.actions.apply("return_book", "B001", actor=LIBRARIAN).status == "completed"
        for name in ("Book", "Loan"):
            a = {o.pk: o.properties for o in pg.objects(name).all()}
            b = {o.pk: o.properties for o in lite.objects(name).all()}
            for row in (*a.values(), *b.values()):
                row.pop("created_at", None)                 # 실행한 시각
            assert a == b, name


@needs_postgres
def test_engine_tables_have_the_same_columns(tmp_path, request):
    """엔진 테이블의 이름과 열은 두 백엔드에서 같아야 한다 (한쪽에만 열을 더하는 실수를 막는다)"""
    from minionto.agent import SessionStore
    from minionto.registry import Registry

    pg_url = request.getfixturevalue("_pg_database")
    _reset_postgres(pg_url)
    lite_url = _create_sqlite(tmp_path / "library.db")
    with OntologyClient.open(LIBRARY, pg_url) as pg, OntologyClient.open(LIBRARY, lite_url) as lite:
        for client in (pg, lite):
            client.actions.ensure_tables()
            SessionStore(client)
        for url in (pg_url, lite_url):
            with Registry(url) as registry:
                registry.history()
        rows = pg.db.execute("SELECT table_schema, table_name, column_name FROM information_schema.columns "
                             "WHERE table_schema IN ('minionto', 'minionto_registry') ORDER BY ordinal_position").fetchall()
        in_pg: dict[str, list[str]] = {}
        for r in rows:
            in_pg.setdefault(f"{r['table_schema']}_{r['table_name']}", []).append(r["column_name"])
        in_lite = {}
        for t in lite.conn.execute("SELECT name FROM sqlite_master WHERE type = 'table' AND name LIKE 'minionto%'").fetchall():
            in_lite[t["name"]] = [c["name"] for c in lite.conn.execute(f"PRAGMA table_info({t['name']})").fetchall()]
        assert sorted(in_pg) == sorted(in_lite) and len(in_pg) >= 9
        for table, cols in in_pg.items():
            assert sorted(cols) == sorted(in_lite[table]), table       # 순서는 다를 수 있다 (행은 이름으로 읽는다)


# ---------------------------------------------------------------- 연결 같이 쓰기
def test_clients_can_share_one_connection_and_roll_back_together(onto):
    """초안 정의를 운영 연결에 붙여 돌리고 통째로 롤백한다 — 빌린 쪽이 닫혀도 주인 연결은 살아 있다"""
    raw = load(LIBRARY).model_dump(by_alias=True, exclude_none=True)
    raw["actions"]["lend_book"]["permission"]["roles"] = ["사서"]           # 초안: AI비서 권한을 뺀다
    draft = OntologyClient(Ontology.model_validate(raw), conn=onto.db, base_dir=LIBRARY.parent, today=TODAY)
    assert draft.db is onto.db and draft.dialect == onto.dialect
    with onto.db.transaction(force_rollback=True):
        assert draft.actions.apply("lend_book", "B002", actor=LIBRARIAN, params={"member": "M001"}).ok
        assert onto.get("Book", "B002")["status"] == "대출중"                 # 같은 트랜잭션이라 보인다
    assert onto.get("Book", "B002")["status"] == "대출가능"                   # 함께 롤백되었다
    draft.close()
    assert not onto.db.closed and onto.get("Book", "B002") is not None
