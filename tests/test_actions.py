"""변경: Action Engine — 검사 순서, 승인, 상태 머신, 동시성, 멱등 키"""

from __future__ import annotations

import threading
import time
from datetime import date

import pytest
from conftest import AI, CHECK_VIOLATION_CODE, LIBRARIAN, LIBRARIAN2, LOCK_TIMEOUT_CODE, MEMBER, SYSTEM, engine_rows, execute

from minionto import QueryError


def lend(onto, book="B002", member="M001", actor=LIBRARIAN, **kw):
    return onto.actions.apply("lend_book", book, actor=actor, params={"member": member}, **kw)


# ================================================================ 실행
def test_lend_book_end_to_end(onto):
    res = onto.actions.apply(
        "lend_book", "B002", actor=LIBRARIAN, params={"member": "M001", "due_date": "2027-02-01"})
    assert res.ok and res.status == "completed", res.messages
    assert res.messages == ["2건 변경"]
    assert [(c["op"], c["object_type"], c["pk"]) for c in res.changes] == \
        [("update", "Book", "B002"), ("create", "Loan", "L000006")]
    assert res.changes[0]["before"] == {"status": "대출가능"} and res.changes[0]["after"] == {"status": "대출중"}
    assert res.events == ["book_lent"]
    assert [(t["pk"], t["from"], t["to"]) for t in res.transitions] == [("B002", "대출가능", "대출중")]
    loan = onto.get("Loan", "L000006")
    assert (loan.member_id, loan.book_id, loan.loaned_at, loan.due_date, loan.returned_at) == \
        ("M001", "B002", date(2027, 1, 18), date(2027, 2, 1), None)
    assert onto.get("Book", "B002").status == "대출중"
    assert lend(onto, "B003", "M003").changes[1]["pk"] == "L000007"            # 채번이 이어진다


def test_dry_run_changes_nothing(onto):
    res = lend(onto, dry_run=True)
    assert res.ok and res.dry_run and len(res.changes) == 2
    assert res.messages == ["2건 변경 (dry-run: 롤백됨)"]
    assert onto.get("Book", "B002").status == "대출가능" and onto.objects("Loan").count() == 5
    assert engine_rows(onto, "action_log") == [] and engine_rows(onto, "outbox") == []
    assert lend(onto).changes[1]["pk"] == "L000006"                           # 번호도 쓰지 않았다


def test_result_is_json_serialisable(onto):
    import json
    d = lend(onto).to_dict()
    assert json.loads(json.dumps(d, ensure_ascii=False))["changes"][1]["after"]["loaned_at"] == "2027-01-18"


# ================================================================ 거부
def test_function_precondition(onto):
    res = lend(onto, "B002", "M002")                                # 한도 1, 대출 중 1
    assert res.status == "rejected" and res.messages == ["회원의 대출 권수가 한도에 찼습니다."]
    assert not res.changes and not res.events
    assert onto.get("Book", "B002").status == "대출가능"


def test_all_reasons_are_reported(onto):
    res = lend(onto, "B007")                                         # 폐기 + 수리 필요
    assert res.status == "rejected"
    assert res.messages == ["현재 상태가 '폐기' 입니다. '도서 대출' 은 대출가능 상태에서만 할 수 있습니다.",
                            "수리가 필요한 도서는 빌려줄 수 없습니다."]


def test_role_and_actor_type(onto):
    res = onto.actions.apply("return_book", "B005", actor=AI)
    assert res.status == "denied" and "AI비서" in res.messages[0]
    # 권한이 없으면 입력 오류도 알려주지 않는다
    res = onto.actions.apply("change_loan_limit", "M001", actor=AI, params={"max_loans": "x"})
    assert res.status == "denied"
    res = onto.actions.apply("return_book", "B005", actor={"id": "bot", "role": "사서", "type": "agent"})
    assert res.status == "denied"
    assert onto.get("Book", "B005").status == "대출중"


def test_invalid_input(onto):
    a = onto.actions
    res = a.apply("change_loan_limit", "M001", actor=LIBRARIAN, params={"max_loans": "x"})
    assert res.status == "invalid" and res.messages == ["parameters.max_loans: 'x' 을 integer 로 바꿀 수 없습니다"]
    assert a.apply("change_loan_limit", "M001", actor=LIBRARIAN).status == "invalid"                # 필수 입력 없음
    assert a.apply("change_loan_limit", "M001", actor=LIBRARIAN, params={"max_loans": 3, "x": 1}).status == "invalid"
    assert lend(onto, "B999").messages == ["Book 'B999' 가 없습니다"]
    assert lend(onto, "B002", "M999").status == "invalid"
    assert a.apply("lend_book", "B002", actor={"id": "x"}, params={"member": "M001"}).status in ("invalid", "denied")
    with pytest.raises(QueryError):
        a.apply("burn_book", "B002", actor=LIBRARIAN)


def test_every_attempt_is_logged(onto):
    lend(onto)
    lend(onto, "B002")                                               # 이미 대출중 → rejected
    onto.actions.apply("return_book", "B002", actor=AI)             # denied
    log = engine_rows(onto, "action_log", "seq")
    assert [r["status"] for r in log] == ["completed", "rejected", "denied"]
    assert log[0]["actor"]["id"] == "U001" and log[0]["params"] == {"member": "M001"}
    assert log[0]["row_hash"] and log[1]["prev_hash"] == log[0]["row_hash"]


# ================================================================ check · available · candidates
def test_check_and_available_do_not_write(onto):
    a = onto.actions
    assert a.check("lend_book", "B002", actor=LIBRARIAN, params={"member": "M001"}).status == "ready"
    chk = a.check("lend_book", "B002", actor=AI)
    assert chk.status == "needs_input" and chk.missing == ["member"] and chk.next_state == "대출중"
    assert a.check("lend_book", "B002", actor=AI, params={"member": "M002"}).status == "rejected"
    assert a.check("lend_book", "B004", actor=AI, params={"member": "M001"}).status == "approval_required"
    av = a.available("Book", "B002", actor=AI)
    assert av.state == {"property": "status", "value": "대출가능", "terminal": False,
                        "next": {"lend_book": "대출중", "discard_book": "폐기"}}
    assert {c.action: c.status for c in av.actions} == {
        "lend_book": "needs_input", "return_book": "denied", "shelve_book": "denied",
        "discard_book": "denied", "record_notice": "denied"}
    assert a.available("Book", "B007", actor=LIBRARIAN).state["terminal"] is True
    assert engine_rows(onto, "action_log") == [] and engine_rows(onto, "approval_requests") == []


def test_candidates_reuse_preconditions(onto):
    a = onto.actions
    cand = a.candidates("lend_book", actor=AI).order_by("book_id")
    assert [o.pk for o in cand] == ["B002", "B003", "B004"]
    assert [o.pk for o in a.candidates("shelve_book", actor=SYSTEM).order_by("book_id")] == ["B008"]   # B006 은 수리 필요
    assert a.candidates("return_book", actor=AI).count() == 0        # 권한 없는 실행자에게는 후보가 없다
    assert [o.pk for o in a.candidates("change_loan_limit", actor=LIBRARIAN).order_by("member_id")] == ["M001", "M002", "M004"]


# ================================================================ 승인
def rare(onto, **kw):
    return lend(onto, "B004", "M001", actor=AI, **kw)


def test_approval_request_keeps_preview(onto):
    res = rare(onto)
    assert res.status == "approval_required" and res.approval_id and not res.changes
    assert res.messages[1] == "승인자 역할: 사서" and res.messages[2].startswith("승인 기한: 2027-01-19 ")
    assert res.messages[3] == "변경 미리보기 2건을 승인 요청에 저장했습니다"
    assert res.events == ["approval_requested"]
    assert onto.get("Book", "B004").status == "대출가능" and onto.objects("Loan").count() == 5   # 미리보기는 롤백
    [req] = onto.actions.pending_approvals()
    assert str(req["approval_id"]) == res.approval_id and req["overdue"] is False
    assert req["requested_by"] == AI and req["params"] == {"member": "M001", "due_date": None} and req["approver_roles"] == ["사서"]
    assert [(c["op"], c["object_type"]) for c in req["preview"]] == [("update", "Book"), ("create", "Loan")]
    assert lend(onto, "B004", "M001").ok                             # 사람(사서)은 승인 없이 실행


def test_duplicate_request_is_reused(onto):
    first, second = rare(onto), rare(onto)
    assert second.status == "approval_required" and second.approval_id == first.approval_id
    assert second.events == [] and "이미 대기 중" in second.messages[-1]
    assert len(onto.actions.pending_approvals()) == 1
    other = lend(onto, "B004", "M003", actor=AI)                     # 입력이 다르면 다른 요청
    assert other.approval_id != first.approval_id


def test_who_can_approve(onto):
    a, req = onto.actions, rare(onto)
    assert a.decide(req.approval_id, AI).status == "denied"
    assert a.decide(req.approval_id, {"id": "bot", "role": "사서", "type": "agent"}).messages == ["승인은 사람만 할 수 있습니다"]
    assert a.decide(req.approval_id, {"id": "agent-01", "role": "사서", "type": "human"}).messages == \
        ["요청자 본인은 승인할 수 없습니다 (직무 분리)"]
    assert len(a.pending_approvals()) == 1


def test_approve_runs_as_requester(onto):
    a, req = onto.actions, rare(onto)
    res = a.decide(req.approval_id, LIBRARIAN, comment="확인")
    assert res.ok and res.approval_id == req.approval_id and res.changes[1]["pk"] == "L000006"
    assert a.pending_approvals() == []
    row = engine_rows(onto, "approval_requests")[0]
    assert (row["status"], row["decided_by"]["id"], row["comment"], str(row["execution_id"])) == \
        ("approved", "U001", "확인", res.execution_id)
    done = [r for r in engine_rows(onto, "action_log", "seq") if r["status"] == "completed"]
    assert done[-1]["actor"]["id"] == "agent-01" and str(done[-1]["approval_id"]) == req.approval_id
    assert [r["event_type"] for r in engine_rows(onto, "outbox", "event_id")] == \
        ["approval_requested", "book_lent", "approval_decided"]
    with pytest.raises(QueryError):
        a.decide(req.approval_id, LIBRARIAN2)                        # 이미 처리된 요청


def test_reject(onto):
    a, req = onto.actions, rare(onto)
    res = a.decide(req.approval_id, LIBRARIAN, approve=False, comment="전시 예정")
    assert res.status == "rejected" and res.messages == ["승인자가 반려했습니다: 전시 예정"]
    assert onto.get("Book", "B004").status == "대출가능"
    assert engine_rows(onto, "approval_requests")[0]["status"] == "rejected"


def test_situation_changed_before_approval(onto):
    a, req = onto.actions, rare(onto)
    assert lend(onto, "B004", "M003").ok                             # 그사이 다른 사람이 빌려 갔다
    res = a.decide(req.approval_id, LIBRARIAN)
    assert res.status == "rejected" and "대출중" in res.messages[0]
    assert engine_rows(onto, "approval_requests")[0]["status"] == "expired"


def test_preview_must_match(onto):
    """승인자가 본 변경과 실제 변경이 다르면 실행하지 않는다"""
    a, req = onto.actions, rare(onto)
    execute(onto, "UPDATE books SET title = title WHERE book_id = 'B004'")      # 무관한 변경은 괜찮다
    execute(onto, "UPDATE {approval_requests} SET preview = '[]'")
    res = a.decide(req.approval_id, LIBRARIAN)
    assert res.status == "rejected" and res.error_code == "state_conflict"
    assert res.messages[0].startswith("승인한 변경 내용과 실제 변경이 다릅니다")
    assert onto.get("Book", "B004").status == "대출가능" and onto.objects("Loan").count() == 5


def test_approval_expiry(onto, connect):
    req = rare(onto)
    later = connect(today="2027-01-20")
    [p] = later.actions.pending_approvals()
    assert p["overdue"] is True
    res = later.actions.decide(req.approval_id, LIBRARIAN)
    assert res.status == "rejected" and "만료" in res.messages[0]
    assert engine_rows(onto, "approval_requests")[0]["status"] == "expired"
    again = lend(later, "B004", "M001", actor=AI)                    # 만료된 요청은 재사용하지 않는다
    assert again.approval_id != req.approval_id
    assert connect(today="2027-01-25").actions.expire_stale() == [again.approval_id]
    assert [r["event_type"] for r in engine_rows(onto, "outbox", "event_id")][-1] == "approval_expired"


# ================================================================ 상태 머신 · 동시성
def test_state_machine_blocks_undeclared_transition(variant):
    def add(raw):
        raw["actions"]["force_lend"] = {
            "display_name": "강제 대출", "target": "Book", "permission": {"roles": ["사서"]},
            "edits": [{"update": "target", "set": {"needs_repair": True}},
                      {"update": "target", "set": {"status": "대출중"}}]}
    c = variant(add)
    res = c.actions.apply("force_lend", "B008", actor=LIBRARIAN)     # 정리중 → 대출중 은 선언되지 않았다
    assert res.status == "rejected" and res.error_code == "state_conflict" and not res.retryable
    assert "허용되지 않은 상태 전이" in res.messages[0]
    book = c.get("Book", "B008")
    assert book.status == "정리중" and book.needs_repair is False     # 앞선 변경까지 롤백


def test_transition_history(onto):
    lend(onto)
    onto.actions.apply("return_book", "B002", actor=LIBRARIAN)
    onto.actions.apply("shelve_book", "B002", actor=LIBRARIAN)
    hist = onto.actions.history("Book", "B002")
    assert [(h["from_state"], h["to_state"], h["action"]) for h in hist] == [
        ("대출가능", "대출중", "lend_book"), ("대출중", "정리중", "return_book"), ("정리중", "대출가능", "shelve_book")]
    assert onto.get("Loan", "L000006").returned_at == date(2027, 1, 18)
    assert onto.get("Loan", "L000003").returned_at == date(2026, 12, 10)       # 이미 반납한 대출은 그대로


def test_expect_detects_stale_read(onto):
    a = onto.actions
    res = a.apply("change_loan_limit", "M001", actor=LIBRARIAN, params={"max_loans": 3}, expect={"max_loans": 9})
    assert res.status == "rejected"
    assert res.messages == ["대상이 그사이 바뀌었습니다: max_loans 예상 '9', 현재 '2'", "최신 상태를 다시 읽고 판단하세요."]
    assert a.apply("change_loan_limit", "M001", actor=LIBRARIAN, params={"max_loans": 3}, expect={"max_loans": 2}).ok


def test_failure_rolls_back_everything(variant, backend):
    def add(raw):
        raw["object_types"]["Notice"]["properties"]["channel"]["values"].append("전화")   # DB 의 CHECK 에는 없는 값
        raw["actions"]["record_notice"]["parameters"]["channel"]["values"].append("전화")
        raw["actions"]["record_notice"]["edits"].insert(0, {"update": "target", "set": {"needs_repair": True}})
    c = variant(add)
    res = c.actions.apply("record_notice", "B002", actor=SYSTEM,
                          params={"event_id": 1, "event_type": "book_lent", "channel": "전화", "attempts": 1})
    assert res.status == "failed", res.messages
    assert not res.retryable and res.error_code == CHECK_VIOLATION_CODE[backend]
    assert res.changes == [] and c.get("Book", "B002").needs_repair is False and c.objects("Notice").count() == 0
    assert [r["status"] for r in engine_rows(c, "action_log")] == ["failed"]       # 실패 기록은 남는다


def test_lock_timeout_is_retryable(connect, backend):
    c1, c2 = connect(), connect()
    c1.actions.lock_timeout, c1.actions.retry_backoff = "300ms", 0.2
    c1.actions.ensure_tables()
    release = threading.Event()

    def hold():
        with c2.db.transaction():
            c2.db.execute("UPDATE books SET title = title WHERE book_id = 'B002'")
            held.set()
            release.wait(10)

    held = threading.Event()
    t = threading.Thread(target=hold)
    t.start()
    try:
        assert held.wait(5)
        res = lend(c1)
        assert res.status == "failed" and res.retryable and res.error_code == LOCK_TIMEOUT_CODE[backend]
        assert res.attempts == 1
        threading.Timer(0.5, release.set).start()
        res = lend(c1, retries=5)
        assert res.ok and res.attempts > 1
    finally:
        release.set()
        t.join()
    log = [r["status"] for r in engine_rows(c1, "action_log", "seq")]
    assert log[-1] == "completed" and set(log[:-1]) <= {"failed"}
    if backend == "postgres":                                        # 실패한 시도도 모두 기록에 남는다
        assert len(log) == res.attempts + 1
    # SQLite 는 다른 쓰기가 DB 를 잡고 있는 동안 실패 기록도 쓸 수 없다 — 그 시도는 결과로만 알린다


def test_concurrent_change_is_detected(connect, backend):
    """읽은 뒤 잠그기 전에 다른 트랜잭션이 링크된 객체를 바꾸면 전체를 롤백하고 다시 시도할 수 있다고 알린다.
    SQLite 는 쓰기 트랜잭션이 하나뿐이라 이런 틈이 없다 — 앞 트랜잭션이 끝난 뒤의 상태를 읽고 실행한다."""
    c1, c2 = connect(), connect()
    c1.actions.ensure_tables()
    held, release, out = threading.Event(), threading.Event(), {}

    def hold():
        with c2.db.transaction():
            c2.db.execute("UPDATE loans SET returned_at = %s WHERE loan_id = 'L000002'", (date(2027, 1, 17),))
            held.set()
            release.wait(10)

    t = threading.Thread(target=hold)
    t.start()
    try:
        assert held.wait(5)
        worker = threading.Thread(target=lambda: out.update(
            res=c1.actions.apply("return_book", "B005", actor=LIBRARIAN)))
        worker.start()
        time.sleep(0.5)                                              # c1 이 대출 기록 잠금을 기다리는 동안
        release.set()
        worker.join(10)
    finally:
        release.set()
        t.join()
    res = out["res"]
    if backend == "sqlite":
        assert res.ok and [c["object_type"] for c in res.changes] == ["Book"]      # 이미 반납 처리된 대출은 건드리지 않는다
        assert c1.get("Loan", "L000002").returned_at == date(2027, 1, 17)
        return
    assert res.status == "rejected" and res.retryable and res.error_code == "state_conflict"
    assert res.messages[0].startswith("동시 변경 감지")
    assert c1.get("Book", "B005").status == "대출중"                  # 도서 변경도 롤백
    assert c1.actions.apply("return_book", "B005", actor=LIBRARIAN, retries=1).ok


# ================================================================ 멱등 키
def test_idempotency_key_replays(onto):
    first = lend(onto, idempotency_key="req-1")
    again = lend(onto, idempotency_key="req-1")
    assert first.ok and not first.replayed
    assert again.replayed and again.status == "completed" and again.execution_id == first.execution_id
    assert again.changes == first.to_dict()["changes"]
    assert onto.objects("Loan").count() == 6
    assert len(engine_rows(onto, "action_log")) == 1
    [key] = engine_rows(onto, "idempotency_keys")
    assert (key["actor_id"], key["key"], key["replays"]) == ("U001", "req-1", 1)


def test_idempotency_key_scope(onto):
    lend(onto, idempotency_key="req-1")
    other = lend(onto, "B003", "M003", idempotency_key="req-1")
    assert other.status == "invalid" and "이미 다른 요청" in other.messages[0]
    assert lend(onto, "B003", "M003", actor=LIBRARIAN2, idempotency_key="req-1").ok     # 실행자마다 따로
    rejected = lend(onto, "B002", "M003", idempotency_key="req-2")
    assert rejected.status == "rejected"
    assert lend(onto, "B002", "M003", idempotency_key="req-2").replayed                 # 거부도 재생된다
    assert not lend(onto, "B004", "M003", dry_run=True, idempotency_key="req-3").replayed
    assert len(engine_rows(onto, "idempotency_keys")) == 3
    assert onto.actions.purge_idempotency_keys("1d") == 0


def test_member_cannot_act_outside_row_policy(onto):
    a = onto.actions
    mine = a.apply("extend_loan", "L000002", actor=MEMBER, params={"due_date": "2027-02-07"})
    assert mine.ok and onto.get("Loan", "L000002").due_date == date(2027, 2, 7)
    theirs = a.apply("extend_loan", "L000001", actor=MEMBER, params={"due_date": "2027-02-07"})
    assert theirs.status in ("denied", "invalid") and onto.get("Loan", "L000001").due_date == date(2027, 1, 12)
    assert a.apply("extend_loan", "L000001", actor=LIBRARIAN, params={"due_date": "2027-02-07"}).ok
    assert a.apply("extend_loan", "L000003", actor=LIBRARIAN, params={"due_date": "2027-02-07"}).messages == \
        ["이미 반납한 대출은 연장할 수 없습니다."]
