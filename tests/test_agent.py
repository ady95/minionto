"""AI 에이전트 도구: 읽은 상태를 근거로 실행, 멱등 키, 사람의 확인, 세션 저장"""

from __future__ import annotations

from decimal import Decimal

import pytest
from conftest import AI, LIBRARIAN, engine_rows, execute

from minionto.agent import AgentSession, SessionStore
from minionto.policy import PolicyError

LEND = {"action": "lend_book", "target": "B003", "params": {"member": "M004"}}


@pytest.fixture
def session(onto):
    return AgentSession(onto, AI, task_id="t1")


def test_only_agents_get_a_session(onto):
    with pytest.raises(ValueError):
        AgentSession(onto, LIBRARIAN)


def test_context_shows_only_what_the_actor_may_do(session):
    ctx = session.context()
    assert ctx["actor"] == AI and ctx["today"] == "2027-01-18"
    assert list(ctx["actions"]) == ["lend_book"] == session.permitted_actions()
    assert ctx["actions"]["lend_book"]["transition"] == "status: 대출가능→대출중"
    assert list(ctx["policies"]["property_policies"]) == ["contact_info"]
    text = session.context_text()
    assert "볼 수 없는 속성 phone" in text and "return_book" not in text.split("# 객체")[0]
    assert [t["function"]["name"] for t in session.tools()] == \
        ["find_objects", "get_object", "call_function", "list_actions", "check_action", "run_action"]
    assert [t["function"]["name"] for t in session.tools("per_action")][-1] == "lend_book"


def test_reading_tools(session):
    found = session.call("find_objects", {"object_type": "Book", "order_by": "book_id", "limit": 2,
                                          "where": [{"field": "status", "op": "eq", "value": "대출가능"}]})
    assert (found["status"], found["count"], found["returned"]) == ("ok", 3, 2)
    assert [r["book_id"] for r in found["rows"]] == ["B002", "B003"] and Decimal(found["rows"][0]["price"]) == 35000
    member = session.call("find_objects", {"object_type": "Member", "limit": 1})["rows"][0]
    assert "phone" not in member                                     # 속성 정책은 도구에도 적용된다
    got = session.call("get_object", {"object_type": "Book", "id": "B001"})
    assert got["object"]["title"] == "온톨로지 입문" and got["links"]["loans"] == {"count": 1}
    assert session.call("get_object", {"object_type": "Book", "id": "B999"})["status"] == "invalid"
    assert session.call("call_function", {"name": "member_summary", "args": {"member": "M004"}})["result"] == \
        {"open": 0, "overdue": 0, "remaining": 2}
    listed = session.call("list_actions", {"object_type": "Book", "id": "B001"})
    assert listed["state"] == "대출중" and [a["action"] for a in listed["actions"]] == ["lend_book"]
    assert listed["actions"][0]["status"] == "rejected"


def test_tool_errors_never_raise(session):
    assert session.call("drop_table", {})["messages"] == ["도구 'drop_table' 이 없습니다"]
    assert session.call("get_object", "{oops")["status"] == "invalid"
    assert session.call("get_object", {"object_type": "Book"})["status"] == "invalid"            # 인자 누락
    assert session.call("find_objects", {"object_type": "Magazine"})["status"] == "invalid"
    hidden = session.call("find_objects", {"object_type": "Member", "where": [{"field": "phone", "op": "not_null"}]})
    assert hidden["status"] == "denied" and "next_step" in hidden
    assert session.call("run_action", {"action": "return_book", "target": "B005"})["status"] == "denied"
    assert [c["status"] for c in session.calls] == ["invalid", "invalid", "invalid", "invalid", "denied", "denied"]


def test_must_read_before_running(session, onto):
    first = session.call("run_action", LEND)
    assert first["status"] == "read_first" and "get_object" in first["next_step"]
    assert onto.get("Book", "B003").status == "대출가능"
    session.call("get_object", {"object_type": "Book", "id": "B003"})
    assert session.call("check_action", LEND)["status"] == "ready"
    preview = session.call("run_action", {**LEND, "dry_run": True})
    assert preview["status"] == "preview" and "execution_id" not in preview
    done = session.call("run_action", LEND)
    assert done["status"] == "completed" and done["idempotency_key"] == "agent:t1:lend_book:B003"
    assert done["changes"][0] == {"op": "update", "object_type": "Book", "pk": "B003", "changed": {"status": "대출가능→대출중"}}
    assert done["changes"][1]["pk"] == "L000006" and done["events"] == ["book_lent"]


def test_repeated_request_is_replayed(session, onto):
    session.call("get_object", {"object_type": "Book", "id": "B003"})
    done = session.call("run_action", LEND)
    again = session.call("run_action", LEND)
    assert again["status"] == "replayed" and again["original_status"] == "completed"
    assert again["execution_id"] == done["execution_id"] and onto.objects("Loan").count() == 6


def test_stale_read_is_refused(session, onto):
    session.call("get_object", {"object_type": "Book", "id": "B003"})
    onto.actions.apply("lend_book", "B003", actor=LIBRARIAN, params={"member": "M003"})     # 그사이 사람이 처리
    out = session.call("run_action", LEND)
    assert out["status"] == "stale" and "다시" in out["next_step"]
    session.call("get_object", {"object_type": "Book", "id": "B003"})                       # 다시 읽으면 새 키로 판단
    out = session.call("run_action", LEND)
    assert out["status"] == "rejected" and out["idempotency_key"] == "agent:t1:lend_book:B003:2"


def test_approval_goes_to_a_person(session, onto):
    session.call("get_object", {"object_type": "Book", "id": "B004"})
    out = session.call("run_action", {"action": "lend_book", "target": "B004", "params": {"member": "M001"}})
    assert out["status"] == "approval_required" and out["approval_id"]
    assert onto.actions.decide(out["approval_id"], LIBRARIAN).ok


def test_call_budget(onto):
    s = AgentSession(onto, AI, max_calls=2)
    s.call("find_objects", {"object_type": "Tag"})
    s.call("find_objects", {"object_type": "Tag"})
    assert s.call("find_objects", {"object_type": "Tag"})["status"] == "budget_exceeded"


def test_row_cap(onto):
    s = AgentSession(onto, AI, max_rows=3)
    out = s.call("find_objects", {"object_type": "Book", "limit": 50})
    assert (out["count"], out["returned"]) == (8, 3) and "count(8)" in out["note"]


def test_confirmation_by_a_person(onto):
    s = AgentSession(onto, AI, task_id="t2", confirm=True)
    s.call("get_object", {"object_type": "Book", "id": "B002"})
    req = {"action": "lend_book", "target": "B002", "params": {"member": "M003"}}
    out = s.call("run_action", req)
    assert out["status"] == "confirmation_required" and len(out["changes"]) == 2
    assert onto.get("Book", "B002").status == "대출가능"               # 미리보기만 했다
    assert s.call("run_action", req)["token"] == out["token"]        # 같은 요청은 같은 토큰
    assert s.confirm("nope")["status"] == "invalid"
    done = s.confirm(out["token"], by=LIBRARIAN)
    assert done["status"] == "completed" and onto.get("Book", "B002").status == "대출중"
    assert s.confirmations[0]["by"] == LIBRARIAN and s.confirmations[0]["execution_id"] == done["execution_id"]
    assert s.confirm(out["token"])["status"] == "invalid"            # 토큰은 한 번만


def test_confirmation_can_be_declined(onto):
    s = AgentSession(onto, AI, confirm=True)
    s.call("get_object", {"object_type": "Book", "id": "B002"})
    out = s.call("run_action", {"action": "lend_book", "target": "B002", "params": {"member": "M003"}})
    assert s.confirm(out["token"], approve=False)["messages"] == ["사용자가 실행을 거절했습니다"]
    assert onto.get("Book", "B002").status == "대출가능" and engine_rows(onto, "action_log") == []


def test_session_survives_a_new_connection(connect):
    c1, c2 = connect(), connect()
    store = SessionStore(c1)
    s = store.open("task-9", AI, confirm=True)
    s.call("get_object", {"object_type": "Book", "id": "B002"})
    out = s.call("run_action", {"action": "lend_book", "target": "B002", "params": {"member": "M003"}})
    store.save("task-9", s)
    store2 = SessionStore(c2)
    assert store2.pending() == [{"session": "task-9", "actor": "agent-01", "token": out["token"],
                                 "action": "lend_book", "target": "B002", "params": {"member": "M003"}}]
    resumed = store2.open("task-9", AI, confirm=True)
    assert resumed.seen == s.seen and len(resumed.calls) == 2
    assert resumed.confirm(out["token"], by=LIBRARIAN)["idempotency_key"] == "agent:task-9:lend_book:B002"
    store2.save("task-9", resumed)
    assert store2.pending() == []
    with pytest.raises(PolicyError):
        store2.open("task-9", {"id": "agent-02", "role": "AI비서", "type": "agent"})
    assert execute(c2, "DELETE FROM {agent_sessions}") == 1
