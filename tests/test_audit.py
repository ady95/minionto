"""감사: 객체 이력 · 실행 추적 · 기록 완전성 점검 · 운영 지표"""

from __future__ import annotations

from conftest import AI, LIBRARIAN, engine_rows, execute

from minionto.audit import AuditLog
from minionto.outbox import Delivery, OutboxDispatcher
from minionto.subscriptions import SubscriptionRunner


def story(onto):
    """AI 가 희귀본 대출을 요청 → 사서 승인 → 반납 → 자동 서가 정리"""
    a = onto.actions
    req = a.apply("lend_book", "B004", actor=AI, params={"member": "M001"})
    lent = a.decide(req.approval_id, LIBRARIAN)
    back = a.apply("return_book", "B004", actor=LIBRARIAN)
    SubscriptionRunner(onto).run_once()
    return req, lent, back


def test_object_history(onto):
    story(onto)
    entries = AuditLog(onto).object_history("Book", "B004")
    assert [e.source for e in entries].count("action") == 4          # 요청·대출·반납·정리
    text = "\n".join(str(e) for e in entries)
    for part in ("lend_book [approval_required] agent-01(agent)", "lend_book 승인 요청 agent-01 → approved (U001)",
                 "lend_book [completed] agent-01(agent): 변경 status 대출가능→대출중", "book_lent [pending, 시도 0]",
                 "return_book [completed] U001(human)", "shelve_book [completed] subscription:auto_shelve(system)"):
        assert part in text, part
    # 대출 기록은 도서를 대상으로 한 실행이 만들고 바꿨다
    loan = [str(e) for e in AuditLog(onto).object_history("Loan", "L000006")]
    assert len(loan) == 2 and "← Book(B004) 대상: 생성" in loan[0] and "returned_at None→2027-01-18" in loan[1]


def test_trace_follows_one_execution(onto):
    req, lent, back = story(onto)
    OutboxDispatcher(onto, {"book_returned": lambda ev, c: Delivery("문자", "M001", "sms-1")}).run_once()
    audit = AuditLog(onto)
    t = audit.trace(lent.execution_id)
    assert t["execution"]["action"] == "lend_book" and t["execution"]["actor"]["id"] == "agent-01"
    assert t["approval"] == [{"status": "approved", "requested_by": "agent-01", "decided_by": "U001", "comment": None}]
    assert [(x["from_state"], x["to_state"]) for x in t["transitions"]] == [("대출가능", "대출중")]
    assert [e["event_type"] for e in t["events"]] == ["book_lent", "approval_decided"]
    t = audit.trace(back.execution_id)
    [ev] = t["events"]
    assert (ev["event_type"], ev["status"], ev["attempts"]) == ("book_returned", "published", 1)
    assert [(d["subscriber"], d["status"], d["result"]) for d in ev["deliveries"]] == [("auto_shelve", "done", "completed")]
    assert audit.trace("00000000-0000-0000-0000-000000000000") == {}


def test_verify_passes_on_untouched_records(onto):
    story(onto)
    assert AuditLog(onto).verify() == []


def test_verify_detects_tampering(onto):
    story(onto)
    audit = AuditLog(onto)
    execute(onto, "UPDATE {action_log} SET actor = '{\"id\": \"U009\", \"role\": \"사서\", \"type\": \"human\"}' "
                  "WHERE action = 'return_book'")
    [f] = audit.verify()
    assert f.check == "chain" and "return_book" in f.message and "변조" in f.message


def test_verify_detects_deleted_record(onto):
    story(onto)
    execute(onto, "DELETE FROM {action_log} WHERE action = 'return_book'")
    found = AuditLog(onto).verify()
    checks = sorted({f.check for f in found})
    assert "chain" in checks and "events" in checks                  # 사슬이 끊기고, 이벤트의 출처가 사라졌다
    assert any("이어지지 않습니다" in f.message for f in found)


def test_verify_detects_missing_transition(onto):
    story(onto)
    execute(onto, "DELETE FROM {state_transitions} WHERE action = 'shelve_book'")
    [f] = AuditLog(onto).verify()
    assert f.check == "transitions" and f.message.startswith("shelve_book")


def test_verify_detects_change_outside_engine(onto):
    story(onto)
    execute(onto, "UPDATE books SET status = '폐기' WHERE book_id = 'B004'")
    [f] = AuditLog(onto).verify()
    assert (f.check, f.message) == ("drift", "Book(B004).status: 마지막 기록 '대출가능', 지금 '폐기' — 엔진 밖에서 바뀌었습니다")
    execute(onto, "DELETE FROM loans WHERE loan_id = 'L000006'")
    assert any(f.message == "Loan(L000006): 기록에는 있는데 지금은 없습니다" for f in AuditLog(onto).verify())


def test_metrics(onto):
    story(onto)
    onto.actions.apply("return_book", "B005", actor=AI)
    onto.objects("Member").secure(AI).all()
    m = AuditLog(onto).metrics()
    assert {(r["actor_type"], r["status"]): r["n"] for r in m["actions"]} == {
        ("agent", "approval_required"): 1, ("agent", "completed"): 1, ("agent", "denied"): 1,
        ("human", "completed"): 1, ("system", "completed"): 1}
    assert [(r["status"], r["n"]) for r in m["approvals"]] == [("approved", 1)] and m["approvals"][0]["avg_sec"] is not None
    assert [(r["status"], r["n"]) for r in m["outbox"]] == [("pending", 4)]
    assert [(r["subscriber"], r["status"], r["result"], r["n"]) for r in m["deliveries"]] == [("auto_shelve", "done", "completed", 1)]
    assert [(r["decision"], r["kind"], r["n"]) for r in m["policy"]] == [("allow", "read", 1)]
    assert m["idempotency"] == {"keys": 1, "replays": 0}
    assert len(engine_rows(onto, "action_log")) == 5
