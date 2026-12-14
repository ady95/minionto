"""MCP 서버: 토큰 범위 · 업무 ID · 도구 형식 · 호출 한도"""

from __future__ import annotations

from datetime import timedelta

import pytest
from conftest import LIBRARY, TODAY, engine_rows

pytest.importorskip("mcp")
pytest.importorskip("jwt")

from minionto.agent import SessionRunner, task_key  # noqa: E402
from minionto.auth import JwtAuth  # noqa: E402
from minionto.mcp_server import MiniOntoMCP  # noqa: E402

AUTH = JwtAuth("test-secret-" + "x" * 32)
ALL = ["objects:read", "functions:call", "actions:apply"]


def principal(scopes=ALL, sub="agent-01"):
    return AUTH.authenticate(AUTH.issue(sub=sub, role="AI비서", actor_type="agent", scopes=scopes,
                                        ttl=timedelta(hours=1)))


def server(**kw) -> MiniOntoMCP:
    return MiniOntoMCP(LIBRARY, auth=AUTH, today=TODAY, **kw)


def lend(mcp, p, task=None, book="B002"):
    mcp.call_tool(p, "get_object", {"object_type": "Book", "id": book}, task)
    return mcp.call_tool(p, "run_action", {"action": "lend_book", "target": book, "params": {"member": "M001"}}, task)


def test_one_token_is_one_task_by_default(db_url, connect):
    p = principal()
    assert lend(server(), p)["status"] == "completed"
    again = lend(server(), p)                                 # 서버가 다시 떠도 같은 업무다
    assert again["status"] == "replayed"
    assert len(engine_rows(connect(), "action_log")) == 1


def test_tasks_keep_their_own_state(db_url, connect):
    p, mcp = principal(), server()
    unread = mcp.call_tool(p, "run_action", {"action": "lend_book", "target": "B002", "params": {"member": "M001"}}, "t1")
    assert unread["status"] == "read_first"
    assert lend(mcp, p, "t1")["status"] == "completed"
    assert lend(mcp, p, "t1")["status"] == "replayed"
    other = lend(mcp, p, "t2")                                # 다른 업무는 다시 읽고 다시 판단한다
    assert other["status"] == "rejected" and "대출중" in other["messages"][0]
    keys = {r["session_key"] for r in engine_rows(connect(), "agent_sessions")}
    assert keys == {f"{p.token_id}:t1", f"{p.token_id}:t2"}
    assert mcp.call_tool(p, "get_object", {"object_type": "Book", "id": "B001"}, "bad task!")["status"] == "invalid"


def test_stdio_task_option(db_url):
    a, b = server(task="new"), server(task="new")
    assert a.task and b.task and a.task != b.task             # 서버를 띄울 때마다 새 업무
    assert server(task="daily-0118").task == "daily-0118" and server().task is None
    with pytest.raises(ValueError):
        server(task="a b")
    assert task_key("jti") == "jti" and task_key("jti", "t1") == "jti:t1"


def test_call_budget_is_per_task(db_url):
    p, mcp = principal(), server(max_calls=2)
    read = {"object_type": "Book", "id": "B001"}
    assert [mcp.call_tool(p, "get_object", read, "t1")["status"] for _ in range(3)] == ["ok", "ok", "budget_exceeded"]
    assert mcp.call_tool(p, "get_object", read, "t2")["status"] == "ok"
    for _ in range(2):
        mcp.call_tool(p, "get_object", read)
    over = mcp.call_tool(p, "get_object", read)               # 업무 ID 없이 쌓였을 때는 해결 방법을 알려 준다
    assert over["status"] == "budget_exceeded" and "--task new" in over["messages"][-1]


def test_per_action_tools(db_url):
    p = principal()
    generic = {t.name for t in server().list_tools(p)}
    assert generic == {"find_objects", "get_object", "call_function", "list_actions", "check_action", "run_action"}
    tools = {t.name: t for t in server(style="per_action").list_tools(p)}
    assert "lend_book" in tools and "run_action" not in tools and "check_action" not in tools
    assert "record_notice" not in tools                       # 이 실행자가 할 수 없는 Action
    schema = tools["lend_book"].input_schema
    assert schema["required"] == ["target", "member"] and set(schema["properties"]) == {"target", "member", "due_date", "dry_run"}
    assert tools["lend_book"].annotations.read_only_hint is False and tools["get_object"].annotations.read_only_hint
    mcp = server(style="per_action")
    mcp.call_tool(p, "get_object", {"object_type": "Book", "id": "B002"})
    assert mcp.call_tool(p, "lend_book", {"target": "B002", "member": "M001", "dry_run": True})["status"] == "preview"
    assert mcp.call_tool(p, "lend_book", {"target": "B002", "member": "M001"})["status"] == "completed"


def test_read_only_token_cannot_run_an_action_by_its_name(db_url, connect):
    p, mcp = principal(["objects:read"]), server()
    assert {t.name for t in mcp.list_tools(p)} == {"find_objects", "get_object", "list_actions", "check_action"}
    assert {t.name for t in server(style="per_action").list_tools(p)} == {"find_objects", "get_object", "list_actions"}
    mcp.call_tool(p, "get_object", {"object_type": "Book", "id": "B002"})
    for name, args in (("run_action", {"action": "lend_book", "target": "B002", "params": {"member": "M001"}}),
                       ("lend_book", {"target": "B002", "member": "M001"})):
        out = mcp.call_tool(p, name, args)
        assert out["status"] == "denied" and "actions:apply" in out["messages"][0], name
    assert mcp.call_tool(p, "no_such_tool", {})["status"] == "invalid"
    c = connect()
    assert c.get("Book", "B002")["status"] == "대출가능" and engine_rows(c, "action_log") == []


def test_runner_serializes_parallel_calls(db_url, connect):
    """도구가 여러 스레드에서 동시에 불려도 연결이 겹치지 않고 세션 기록이 빠지지 않는다"""
    from concurrent.futures import ThreadPoolExecutor

    runner = SessionRunner(LIBRARY, today=TODAY, max_calls=100)
    actor = {"id": "agent-01", "role": "AI비서", "type": "agent"}
    books = [f"B00{i}" for i in range(1, 9)]
    with ThreadPoolExecutor(8) as pool:
        outs = list(pool.map(lambda b: runner.call("task-p", actor, "get_object", {"object_type": "Book", "id": b}), books))
    assert [o["status"] for o in outs] == ["ok"] * 8
    with runner.session("task-p", actor) as s:
        assert len(s.calls) == 8 and {pk for _, pk in s.seen} == set(books)
    other = runner.call("task-p", {"id": "agent-02", "role": "AI비서", "type": "agent"}, "get_object",
                        {"object_type": "Book", "id": "B001"})
    assert other["status"] == "denied"                        # 남의 세션은 이어 쓰지 못한다


def test_confirmation_by_elicitation(db_url, connect):
    """--confirm elicit: 서버가 실행 전에 클라이언트의 사용자에게 미리보기를 보여 주고 묻는다"""
    import asyncio

    import mcp_types as types
    from mcp import Client

    tok = AUTH.issue(sub="agent-01", role="AI비서", actor_type="agent", scopes=ALL, ttl=timedelta(hours=1))
    run = {"action": "lend_book", "target": "B002", "params": {"member": "M001"}}
    asked: list[str] = []

    def answering(action, confirm=None):
        async def on_elicit(ctx, params):
            asked.append(params.message)
            return types.ElicitResult(action=action, content=None if confirm is None else {"confirm": confirm})
        return on_elicit

    async def lend_with(callback, book="B002", mode="auto"):
        srv = MiniOntoMCP(LIBRARY, auth=AUTH, today=TODAY, stdio_token=tok, confirm="elicit").server()
        async with Client(srv, elicitation_callback=callback, mode=mode) as c:
            await c.call_tool("get_object", {"object_type": "Book", "id": book})
            return (await c.call_tool("run_action", {**run, "target": book})).structured_content

    def status(book):
        c = connect()
        try:
            return c.get("Book", book)["status"]
        finally:
            c.close()

    assert asyncio.run(lend_with(answering("accept", False)))["status"] == "rejected" and status("B002") == "대출가능"
    assert "update Book(B002)" in asked[0] and "agent-01" in asked[0]
    assert asyncio.run(lend_with(answering("cancel")))["status"] == "confirmation_required"   # 확인 대기로 남는다
    assert asyncio.run(lend_with(None))["status"] == "confirmation_required"                  # 물을 수 없는 클라이언트
    assert status("B002") == "대출가능"
    assert asyncio.run(lend_with(answering("decline"), mode="legacy"))["status"] == "rejected"   # 서버가 바로 묻는 연결
    assert len(asked) == 3 and status("B002") == "대출가능"
    done = asyncio.run(lend_with(answering("accept", True), mode="legacy"))
    assert done["status"] == "completed" and status("B002") == "대출중"
    with SessionRunner(LIBRARY, today=TODAY).session(principal().token_id, {"id": "x", "role": "AI비서", "type": "agent"}) as s:
        assert s.confirmations == []                                                          # 다른 토큰의 세션은 비어 있다
