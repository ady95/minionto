"""생성 SQL 기준 파일 — 엔진 내부를 고쳐도 PostgreSQL 로 나가는 SQL 이 한 글자도 바뀌지 않았음을 확인한다

    tests/golden/queries.sql · queries_sqlite.sql       조회 SQL (ObjectSet.sql()) — DB 없이 비교
    tests/golden/scenario_postgres.sql · scenario_sqlite.sql
                                          대출 → 승인 → 반납 → 발송 → 구독 → 감사 시나리오에서 실행된 모든 SQL

SQL 이 의도적으로 바뀌었을 때만 기준 파일을 다시 만든다:

    MINIONTO_UPDATE_GOLDEN=1 uv run pytest tests/test_golden_sql.py
"""

from __future__ import annotations

import os
import re
from pathlib import Path

import pytest
from conftest import AI, LIBRARIAN, LIBRARY, MEMBER, SYSTEM, TODAY

from minionto import OntologyClient

GOLDEN = Path(__file__).parent / "golden"
UPDATE = os.environ.get("MINIONTO_UPDATE_GOLDEN") == "1"


def compare(name: str, text: str) -> None:
    path = GOLDEN / name
    if UPDATE:
        path.write_text(text, encoding="utf-8", newline="\n")
        return
    assert path.exists(), f"기준 파일이 없습니다: {path} (MINIONTO_UPDATE_GOLDEN=1 로 만드세요)"
    expected = path.read_text(encoding="utf-8")
    if text != expected:
        got, want = text.splitlines(), expected.splitlines()
        at = next((i for i, (a, b) in enumerate(zip(got, want)) if a != b), min(len(got), len(want)))
        pytest.fail(f"{name} 과 다릅니다 ({at + 1}번째 줄)\n  기준: {want[at] if at < len(want) else '(끝)'}\n"
                    f"  지금: {got[at] if at < len(got) else '(끝)'}", pytrace=False)


# ================================================================ 조회 SQL (DB 불필요)
def queries(c: OntologyClient) -> dict:
    open_loan = {"link": "loans", "where": {"field": "returned_at", "op": "is_null"}}
    return {
        "eq": c.objects("Book").where(status="대출가능"),
        "in_list": c.objects("Book").where(status=["대출중", "정리중"]).order_by("book_id"),
        "not_in": c.objects("Book").where({"field": "status", "op": "not_in", "value": ["폐기"]}),
        "empty_in": c.objects("Book").where({"field": "status", "op": "in", "value": []}),
        "null_safe_ne": c.objects("Book").where({"field": "needs_repair", "op": "ne", "value": True}),
        "is_null_not_null": c.objects("Loan").where({"field": "returned_at", "op": "is_null"}).where(
            {"field": "due_date", "op": "not_null"}),
        "logic": c.objects("Book").where({"any": [
            {"field": "price", "op": "gte", "value": 100000},
            {"all": [{"field": "category", "op": "eq", "value": "과학"}, {"field": "price", "op": "lt", "value": 20000}]},
            {"not": {"field": "rare", "op": "eq", "value": False}}]}),
        "today": c.objects("Loan").where({"field": "due_date", "op": "lt", "value": "$today"}),
        "date_range": c.objects("Loan").where({"field": "loaned_at", "op": "gte", "value": "2027-01-01"}).where(
            {"field": "loaned_at", "op": "lte", "value": "2027-01-31"}),
        "path_join": c.objects("Loan").where({"field": "book.category", "op": "eq", "value": "기술"}).where(
            {"field": "member.grade", "op": "in", "value": ["우수", "명예"]}).order_by("book.title", "-loan_id"),
        "some": c.objects("Member").where({"some": open_loan}),
        "none": c.objects("Member").where({"none": open_loan}),
        "nested_some": c.objects("Member").where({"some": {"link": "loans", "where": {
            "all": [{"field": "book.rare", "op": "eq", "value": True}, {"field": "returned_at", "op": "is_null"}]}}}),
        "many_to_many": c.objects("Book").where({"some": {"link": "tags", "where": {"field": "name", "op": "eq", "value": "데이터"}}}),
        "pivot_many": c.objects("Member").where(member_id="M001").pivot("loans"),
        "pivot_chain": c.objects("Member").where(grade="우수").pivot("loans").pivot("book").order_by("book_id"),
        "pivot_through": c.objects("Tag").where(name="입문").pivot("books").where(status="대출가능"),
        "pivot_through_back": c.objects("Book").where(category="기술").pivot("tags").order_by("tag_id"),
        "enum_order": c.objects("Member").order_by("grade", "-member_id"),
        "enum_order_path": c.objects("Loan").order_by("-member.grade", "loan_id").limit(2),
        "page": c.objects("Book").order_by("-price").limit(2).offset(4),
        "quoting": c.objects("Book").where(title="x' OR '1'='1"),
        "decimal_bool": c.objects("Book").where({"field": "price", "op": "gt", "value": "19500.50"}).where(rare=True),
        "params": c.objects("Loan").where({"field": "member_id", "op": "eq", "value": "$params.who"}).bind(who="M001"),
        "actor": c.objects("Loan").where({"field": "member_id", "op": "eq", "value": "$actor.id"}).as_actor(MEMBER),
        "row_policy": c.objects("Loan").secure(MEMBER).order_by("loan_id"),
        "row_policy_pivot": c.objects("Book").secure(MEMBER).where(book_id="B005").pivot("loans").pivot("member"),
        "property_policy": c.objects("Member").secure(AI).order_by("member_id"),
        "candidates": c.actions.candidates("lend_book", actor=AI),
        "candidates_no_actor": c.actions.candidates("discard_book"),
        "candidates_member": c.actions.candidates("extend_loan", actor=MEMBER),
    }


def compiled(c: OntologyClient) -> dict:
    q = c.objects("Loan").where({"field": "returned_at", "op": "is_null"})
    return {
        "rows": q.order_by("loan_id")._compile(select=[(p, p) for p in ("loan_id", "member.name", "book.title")]),
        "count": q._copy(order=())._compile(aggregates=[("n", "count", None)], group=[], paged=False),
        "count_by": c.objects("Loan")._compile(group=["member.grade"], aggregates=[("count", "count", None)], paged=False),
        "aggregate": c.objects("Book").where(category="과학")._compile(
            aggregates=[("total", "sum", "price"), ("top", "max", "price"), ("low", "min", "price"),
                        ("mean", "avg", "price"), ("n", "count", None)], group=[], paged=False),
    }


@pytest.mark.parametrize("name, url", [("queries.sql", "postgresql://localhost/none"),
                                       ("queries_sqlite.sql", "sqlite:///none.db")])
def test_query_sql_is_unchanged(name, url):
    c = OntologyClient.open(LIBRARY, url, today=TODAY)               # 연결하지 않는다 — 표기는 URL 이 정한다
    parts = [f"-- {name}\n{q.sql()}\n" for name, q in queries(c).items()]
    parts += [f"-- {name}\n{q.as_string(c.dialect)}\n" for name, q in compiled(c).items()]
    compare(name, "\n".join(parts))


# ================================================================ 시나리오에서 실행된 SQL
def record_sql(db, log: list[str]) -> None:
    """백엔드가 실행하는 SQL 을 순서대로 모은다 (값은 %s 자리표시자 그대로). 백엔드 안에서 나가는 SQL 도 포함"""
    run = db.execute

    def execute(query, params=None):
        text = db.as_string(query)
        log.append("\n".join(line.rstrip() for line in text.strip().splitlines()))
        return run(query, params)

    db.execute = execute


def test_scenario_sql_is_unchanged(onto, backend):
    from minionto.audit import AuditLog
    from minionto.outbox import Delivery, OutboxDispatcher
    from minionto.subscriptions import SubscriptionRunner

    a = onto.actions
    a.ensure_tables()
    log: list[str] = []
    record_sql(onto.db, log)

    def step(title: str) -> None:
        log.append(f"-- ===== {title}")

    step("조회")
    onto.objects("Loan").secure(MEMBER).order_by("loan_id").rows("loan_id", "book.title")
    onto.functions.call("member_summary", member="M002")
    step("판단만")
    a.available("Book", "B002", actor=AI)
    a.check("lend_book", "B002", actor=AI, params={"member": "M002"})
    step("대출 (dry-run → 실행, 멱등 키)")
    a.apply("lend_book", "B002", actor=LIBRARIAN, params={"member": "M001"}, dry_run=True)
    a.apply("lend_book", "B002", actor=LIBRARIAN, params={"member": "M001"}, idempotency_key="k1", expect={"status": "대출가능"})
    a.apply("lend_book", "B002", actor=LIBRARIAN, params={"member": "M001"}, idempotency_key="k1", expect={"status": "대출가능"})
    step("거부 · 권한 없음 · 잘못된 입력")
    a.apply("lend_book", "B003", actor=LIBRARIAN, params={"member": "M002"})
    a.apply("return_book", "B002", actor=AI)
    a.apply("lend_book", "B999", actor=LIBRARIAN, params={"member": "M001"})
    a.apply("extend_loan", "L000001", actor=MEMBER, params={"due_date": "2027-02-07"})
    step("승인 요청 → 중복 요청 → 승인")
    req = a.apply("lend_book", "B004", actor=AI, params={"member": "M003"})
    a.apply("lend_book", "B004", actor=AI, params={"member": "M003"})
    a.pending_approvals()
    a.decide(req.approval_id, LIBRARIAN, comment="확인")
    step("승인 요청 → 반려, 만료 정리")
    req = a.apply("lend_book", "B004", actor=AI, params={"member": "M003"})   # 이미 대출중 → 거부
    a.expire_stale()
    step("반납 (링크 객체 갱신) → 구독 → 발송 → 결과 기록")
    a.apply("return_book", "B002", actor=LIBRARIAN, params={"damaged": False})
    SubscriptionRunner(onto).run_once()

    def record(ev, delivery):
        a.apply("record_notice", ev["target_pk"], actor=SYSTEM, idempotency_key=f"notice:{ev['event_id']}",
                params={"event_id": ev["event_id"], "event_type": ev["event_type"], "channel": "문자",
                        "attempts": ev["attempts"] + 1})

    d = OutboxDispatcher(onto, {"book_lent": lambda ev, c: Delivery("문자", "M001", "sms"),
                                "book_returned": lambda ev, c: (_ for _ in ()).throw(RuntimeError("일시 장애"))},
                         on_delivered=record, max_attempts=1)
    d.run_once()
    d.pending()
    step("이력 · 감사")
    a.history("Book", "B002")
    audit = AuditLog(onto)
    audit.object_history("Book", "B002")
    returned = onto.conn.execute(f"SELECT execution_id FROM {onto.db.table('action_log')} "       # 기록하지 않는 조회
                                 "WHERE action = 'return_book' AND status = 'completed'").fetchone()
    audit.trace(str(returned["execution_id"]))
    assert audit.verify() == []
    audit.metrics()
    onto.policy.decisions()
    a.purge_idempotency_keys("1d")

    text = "\n;\n".join(log) + "\n"
    text = re.sub(r"(-- =====[^\n]*)\n;\n", r"\n\1\n", text).lstrip("\n")
    assert "INSERT INTO" in text
    if backend == "postgres":
        assert "FOR UPDATE" in text and "SKIP LOCKED" in text
    compare(f"scenario_{backend}.sql", text)
