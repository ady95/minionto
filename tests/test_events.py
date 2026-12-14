"""이벤트: 아웃박스 발송 · 구독(이벤트로 이어지는 Action)"""

from __future__ import annotations

from conftest import LIBRARIAN, SYSTEM, engine_rows, execute

from minionto.outbox import Delivery, DeliveryError, OutboxDispatcher, SimulatedCrash, outbox_rows, requeue
from minionto.subscriptions import SubscriptionRunner


def lend(onto, book="B002", member="M001"):
    return onto.actions.apply("lend_book", book, actor=LIBRARIAN, params={"member": member})


class Sms:
    """가짜 외부 발송 — 멱등 키를 기억해 같은 요청은 한 번만 보낸다"""
    def __init__(self, fail: int = 0, error: Exception | None = None):
        self.sent, self.calls, self.fail, self.error = {}, 0, fail, error

    def __call__(self, ev, client):
        self.calls += 1
        if self.calls <= self.fail:
            raise self.error or DeliveryError("통신사 응답 없음")
        key = OutboxDispatcher.idempotency_key(ev)
        dup = key in self.sent
        self.sent.setdefault(key, ev["target_pk"])
        return Delivery("문자", ev["payload"]["params"].get("member") or "-", f"sms-{len(self.sent)}", duplicate=dup)


def record(ev, delivery, client):
    res = client.actions.apply("record_notice", ev["target_pk"], actor=SYSTEM, idempotency_key=f"notice:{ev['event_id']}",
                               params={"event_id": ev["event_id"], "event_type": ev["event_type"],
                                       "channel": delivery.channel, "attempts": ev["attempts"] + 1})
    return None if res.ok else "; ".join(res.messages)


# ================================================================ 아웃박스
def test_event_is_written_with_the_change(onto):
    res = lend(onto)
    [ev] = engine_rows(onto, "outbox")
    assert (ev["event_type"], ev["object_type"], ev["target_pk"], ev["status"], ev["attempts"]) == \
        ("book_lent", "Book", "B002", "pending", 0)
    assert str(ev["execution_id"]) == res.execution_id
    assert ev["payload"]["action"] == "lend_book" and ev["payload"]["actor"]["id"] == "U001"
    assert [c["op"] for c in ev["payload"]["changes"]] == ["update", "create"]
    lend(onto, "B002")                                               # 거부된 실행은 이벤트를 남기지 않는다
    assert len(engine_rows(onto, "outbox")) == 1


def test_dispatch_and_record_result(onto):
    lend(onto)
    lend(onto, "B003", "M003")
    sms = Sms()
    d = OutboxDispatcher(onto, {"book_lent": sms}, on_delivered=lambda ev, dl: record(ev, dl, onto))
    out = d.run_once()
    assert [(o.event_type, o.target, o.result, o.attempts) for o in out] == \
        [("book_lent", "B002", "published", 1), ("book_lent", "B003", "published", 1)]
    assert out[0].delivery.recipient == "M001" and d.pending() == 0 and d.run_once() == []
    assert [r["status"] for r in outbox_rows(onto)] == ["published", "published"]
    notices = onto.objects("Notice").order_by("notice_id").all()
    assert [(n.pk, n.book_id, n.channel, n.attempts) for n in notices] == \
        [("N00001", "B002", "문자", 1), ("N00002", "B003", "문자", 1)]
    assert notices[0].book.title == "PostgreSQL 실전" and notices[0].sent_at is not None


def test_only_handled_event_types_are_taken(onto):
    lend(onto)
    onto.actions.apply("return_book", "B002", actor=LIBRARIAN)
    d = OutboxDispatcher(onto, {"book_returned": Sms()})
    assert [o.event_type for o in d.run_once()] == ["book_returned"]
    assert [r["status"] for r in outbox_rows(onto)] == ["pending", "published"]
    assert [r["event_type"] for r in outbox_rows(onto, status="pending")] == ["book_lent"]


def test_retry_then_success(onto):
    lend(onto)
    sms = Sms(fail=2)
    d = OutboxDispatcher(onto, {"book_lent": sms}, backoff=0.05)
    first = d.run_once()
    assert first[0].result == "retry" and first[0].extra["next_in"] == 0.05 and "통신사 응답 없음" in first[0].detail
    assert d.run_once() == []                                        # 아직 다시 보낼 시각이 아니다
    out = d.run_until_idle(timeout=5, poll=0.02)
    assert [o.result for o in out] == ["retry", "published"] and out[-1].attempts == 3
    row = outbox_rows(onto)[0]
    assert (row["status"], row["attempts"]) == ("published", 3)


def test_dead_letter_and_requeue(onto):
    lend(onto)
    lend(onto, "B003", "M003")
    dead = []
    d = OutboxDispatcher(onto, {"book_lent": Sms(fail=99)}, max_attempts=2, backoff=0.01,
                         on_dead=lambda ev, err: dead.append((ev["target_pk"], err)))
    out = d.run_until_idle(timeout=5, poll=0.02)
    assert sorted((o.target, o.result) for o in out) == \
        [("B002", "dead"), ("B002", "retry"), ("B003", "dead"), ("B003", "retry")]
    assert sorted(dead) == [("B002", "통신사 응답 없음"), ("B003", "통신사 응답 없음")]
    rows = outbox_rows(onto, status="dead")
    assert len(rows) == 2 and rows[0]["last_error"] == "통신사 응답 없음" and d.pending() == 0
    assert requeue(onto, rows[0]["event_id"]) and not requeue(onto, rows[0]["event_id"])
    ok = OutboxDispatcher(onto, {"book_lent": Sms()}).run_once()
    assert [(o.result, o.attempts) for o in ok] == [("published", 1)]


def test_permanent_failure_is_not_retried(onto):
    lend(onto)
    d = OutboxDispatcher(onto, {"book_lent": Sms(fail=1, error=DeliveryError("수신 거부", retryable=False))})
    [o] = d.run_once()
    assert o.result == "dead" and o.attempts == 1 and "다시 보내도 안 됨" in o.detail
    lend(onto, "B003", "M003")
    [o] = OutboxDispatcher(onto, {"book_lent": Sms(fail=1, error=RuntimeError("연결 끊김"))}, backoff=0.01).run_once()
    assert o.result == "retry" and o.detail.startswith("RuntimeError: 연결 끊김")   # 모르는 오류는 일시적인 것으로


def test_same_target_keeps_order(onto):
    """앞선 이벤트가 재시도 대기 중이면 같은 대상의 다음 이벤트는 기다린다"""
    lend(onto)
    onto.actions.apply("return_book", "B002", actor=LIBRARIAN)
    lend(onto, "B003", "M003")
    sms = Sms(fail=1)
    d = OutboxDispatcher(onto, {"book_lent": sms, "book_returned": sms}, backoff=0.2)
    assert [(o.target, o.event_type, o.result) for o in d.run_once()] == \
        [("B002", "book_lent", "retry"), ("B003", "book_lent", "published")]
    out = d.run_until_idle(timeout=5, poll=0.02)
    assert [(o.target, o.event_type, o.result) for o in out] == \
        [("B002", "book_lent", "published"), ("B002", "book_returned", "published")]


def test_crash_after_send_is_absorbed_by_idempotency(onto):
    """발송은 됐는데 기록 전에 죽으면 다시 보낸다 — 외부가 멱등 키로 걸러 한 번만 나간다"""
    import pytest
    lend(onto)
    sms = Sms()
    d = OutboxDispatcher(onto, {"book_lent": sms}, on_delivered=lambda ev, dl: record(ev, dl, onto))
    d.crash_after_send = True
    with pytest.raises(SimulatedCrash):
        d.run_once()
    assert outbox_rows(onto)[0]["status"] == "pending" and len(sms.sent) == 1
    d.crash_after_send = False
    [o] = d.run_once()
    assert o.result == "published" and o.delivery.duplicate and "중복" in o.detail
    assert sms.calls == 2 and len(sms.sent) == 1 and onto.objects("Notice").count() == 1


def test_two_workers_do_not_take_the_same_event(connect, backend):
    if backend == "sqlite":
        import pytest
        pytest.skip("SQLite 는 쓰기 트랜잭션이 하나뿐이라 작업자가 한 번에 하나씩만 돈다 (나눠 처리하지 않는다)")
    c1, c2 = connect(), connect()
    lend(c1)
    seen = []

    def handler(ev, client):
        # 첫 작업자가 이벤트를 잡고 있는 동안 두 번째 작업자가 돈다 — 잠긴 이벤트는 건너뛴다
        seen.append(len(OutboxDispatcher(c2, {"book_lent": Sms()}).run_once()))
        return Delivery("문자", "M001", "sms-1")

    out = OutboxDispatcher(c1, {"book_lent": handler}).run_once()
    assert [o.result for o in out] == ["published"] and seen == [0]


# ================================================================ 구독
def test_subscription_runs_follow_up_action(onto):
    lend(onto)
    onto.actions.apply("return_book", "B002", actor=LIBRARIAN, params={"damaged": False})
    runner = SubscriptionRunner(onto)
    [h] = runner.run_once()
    assert (h.subscriber, h.event_type, h.target, h.status, h.result, h.detail) == \
        ("auto_shelve", "book_returned", "B002", "done", "completed", "1건 변경")
    assert onto.get("Book", "B002").status == "대출가능"
    assert runner.run_once() == []                                   # 한 번만 처리
    log = engine_rows(onto, "action_log", "seq")[-1]
    assert log["action"] == "shelve_book" and log["actor"] == {"id": "subscription:auto_shelve", "role": "시스템", "type": "system"}
    [d] = engine_rows(onto, "event_deliveries")
    assert (d["subscriber"], d["status"], d["result"], str(d["execution_id"])) == \
        ("auto_shelve", "done", "completed", str(log["execution_id"]))


def test_subscription_skips_when_rule_says_no(onto):
    lend(onto)
    onto.actions.apply("return_book", "B002", actor=LIBRARIAN, params={"damaged": True})
    [h] = SubscriptionRunner(onto).run_once()
    assert (h.status, h.result, h.detail) == ("skipped", "rejected", "수리가 끝나지 않은 도서는 서가에 꽂을 수 없습니다.")
    assert onto.get("Book", "B002").status == "정리중" and onto.get("Book", "B002").needs_repair is True
    assert SubscriptionRunner(onto).run_once() == []


def test_subscription_replay_does_not_repeat_the_action(onto):
    lend(onto)
    onto.actions.apply("return_book", "B002", actor=LIBRARIAN)
    runner = SubscriptionRunner(onto)
    runner.run_once()
    lend(onto, "B002", "M003")                                       # 다시 대출·반납 — 새 이벤트가 하나 더 생긴다
    onto.actions.apply("return_book", "B002", actor=LIBRARIAN)
    assert runner.replay("auto_shelve") == 1                         # 처리 기록을 지우고 처음부터 다시
    assert [h.result for h in runner.run_once()] == ["completed (replayed)", "completed"]
    assert sum(r["action"] == "shelve_book" for r in engine_rows(onto, "action_log")) == 2
    assert onto.get("Book", "B002").status == "대출가능"


def test_two_runners_handle_an_event_once(connect):
    c1, c2 = connect(), connect()
    lend(c1)
    c1.actions.apply("return_book", "B002", actor=LIBRARIAN)
    done = SubscriptionRunner(c1).run_once() + SubscriptionRunner(c2).run_once()
    assert [h.status for h in done] == ["done"]
    assert execute(c1, "DELETE FROM {event_deliveries}") == 1
