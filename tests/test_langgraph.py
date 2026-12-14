"""LangGraph 연동 — 모델 자리에 정해진 도구 호출을 내는 가짜 모델을 써서 네트워크 없이 돈다"""

from __future__ import annotations

import json

import pytest
from conftest import AI, LIBRARIAN, LIBRARY, MEMBER, TODAY, engine_rows

pytest.importorskip("langgraph.graph")

from langchain_core.language_models.chat_models import BaseChatModel  # noqa: E402
from langchain_core.messages import AIMessage, ToolMessage  # noqa: E402
from langchain_core.outputs import ChatGeneration, ChatResult  # noqa: E402
from langgraph.checkpoint.memory import InMemorySaver  # noqa: E402
from langgraph.types import Command  # noqa: E402

from minionto.langgraph import OntologyTools, build_agent, pending, sqlite_saver, tools_for  # noqa: E402


class Scripted(BaseChatModel):
    """정해진 응답을 순서대로 낸다"""
    script: list = []
    seen: list = []                     # 호출마다 받은 메시지 수
    bound: list = []

    @property
    def _llm_type(self) -> str:
        return "scripted"

    def bind_tools(self, tools, **kw):
        self.bound = list(tools)
        return self

    def _generate(self, messages, stop=None, run_manager=None, **kw):
        self.seen.append(len(messages))
        return ChatResult(generations=[ChatGeneration(message=self.script.pop(0))])


def tool(name: str, **args) -> AIMessage:
    call_id = "c" + str(abs(hash(json.dumps([name, args], sort_keys=True, ensure_ascii=False))))[:10]
    return AIMessage(content="", tool_calls=[{"name": name, "args": args, "id": call_id}])


def say(text: str) -> AIMessage:
    return AIMessage(content=text)


READ = tool("get_object", object_type="Book", id="B002")
LEND = tool("run_action", action="lend_book", target="B002", params={"member": "M001"})
ASK = {"messages": [("user", "김하늘 회원에게 B002 를 빌려줘")]}


def cfg(task: str = "task-1") -> dict:
    return {"configurable": {"thread_id": task}}


def results(out: dict) -> list[dict]:
    return [json.loads(m.content) for m in out["messages"] if isinstance(m, ToolMessage)]


def agent(script, **kw):
    kw.setdefault("checkpointer", InMemorySaver())
    model = Scripted(script=list(script), seen=[], bound=[])
    return build_agent(LIBRARY, model, actor=AI, today=TODAY, **kw), model


def test_read_then_run(db_url, connect):
    graph, model = agent([READ, LEND, say("빌려줬습니다.")])
    out = graph.invoke(ASK, cfg())
    assert [r["status"] for r in results(out)] == ["ok", "completed"] and out["messages"][-1].content == "빌려줬습니다."
    c = connect()
    assert c.get("Book", "B002")["status"] == "대출중"
    [log] = engine_rows(c, "action_log")
    assert log["actor"]["id"] == "agent-01" and log["actor"]["type"] == "agent"       # 감사 기록의 실행자는 에이전트
    names = [t["function"]["name"] for t in model.bound]
    assert names == ["find_objects", "get_object", "call_function", "list_actions", "check_action", "run_action"]
    assert model.seen == [2, 4, 6]                                                    # 시스템 지침 + 대화


def test_engine_rules_reach_the_model(db_url, connect):
    graph, model = agent([LEND,                                                       # 읽지 않고 실행
                          tool("run_action", action="return_book", target="B001"),    # 권한 밖 Action
                          tool("get_object", object_type="Book", id="B001"),
                          tool("run_action", action="lend_book", target="B001", params={"member": "M003"}),
                          say("할 수 없습니다.")])
    out = graph.invoke(ASK, cfg())
    got = results(out)
    assert [r["status"] for r in got] == ["read_first", "denied", "ok", "rejected"]
    assert all("next_step" in r for r in got if r["status"] != "ok")
    assert [m.status for m in out["messages"] if isinstance(m, ToolMessage)] == ["error", "error", "success", "error"]
    run_action = next(t["function"] for t in model.bound if t["function"]["name"] == "run_action")
    assert run_action["parameters"]["properties"]["action"]["enum"] == ["lend_book"]   # 할 수 없는 Action 은 목록에 없다
    assert engine_rows(connect(), "action_log", "seq")[-1]["status"] == "rejected"
    assert connect().get("Book", "B002")["status"] == "대출가능"


def test_confirmation_interrupts_and_resumes(db_url, connect):
    graph, _ = agent([READ, LEND, say("빌려줬습니다.")], confirm=True)
    out = graph.invoke(ASK, cfg())
    [ask] = pending(out)
    assert ask["type"] == "confirmation" and ask["tool"] == "run_action" and ask["task_id"] == "task-1"
    assert [c["object_type"] for c in ask["changes"]] == ["Book", "Loan"]
    assert connect().get("Book", "B002")["status"] == "대출가능"                       # 아직 아무것도 바뀌지 않았다
    out = graph.invoke(Command(resume={"approve": True, "by": LIBRARIAN}), cfg())
    assert pending(out) == [] and results(out)[-1]["status"] == "completed"
    c = connect()
    assert c.get("Book", "B002")["status"] == "대출중" and len(engine_rows(c, "action_log")) == 1
    tools = OntologyTools(LIBRARY, actor=AI, today=TODAY)
    with tools.session("task-1") as s:
        assert s.confirmations[0]["by"] == LIBRARIAN and s.confirmations[0]["approve"] is True


def test_confirmation_can_be_declined(db_url, connect):
    graph, _ = agent([READ, LEND, say("실행하지 않았습니다.")], confirm=True)
    graph.invoke(ASK, cfg())
    out = graph.invoke(Command(resume=False), cfg())
    assert results(out)[-1]["status"] == "rejected" and out["messages"][-1].content == "실행하지 않았습니다."
    c = connect()
    assert c.get("Book", "B002")["status"] == "대출가능" and engine_rows(c, "action_log") == []


def test_resume_in_a_new_process(db_url, connect, tmp_path):
    """그래프 상태는 체크포인터에, 도구 세션은 엔진 DB 에 — 둘 다 업무 ID 로 이어진다"""
    pytest.importorskip("langgraph.checkpoint.sqlite")
    saver = sqlite_saver(tmp_path / "checkpoints.db")                                 # 업무 DB 와 다른 파일
    first = build_agent(LIBRARY, Scripted(script=[READ, LEND], seen=[], bound=[]), actor=AI, today=TODAY,
                        checkpointer=saver, confirm=True)
    assert pending(first.invoke(ASK, cfg("task-7")))
    saver.conn.close()

    saver = sqlite_saver(tmp_path / "checkpoints.db")                                 # 새 프로세스라고 치고 전부 새로 만든다
    second = build_agent(LIBRARY, Scripted(script=[say("빌려줬습니다.")], seen=[], bound=[]), actor=AI, today=TODAY,
                         checkpointer=saver, confirm=True)
    out = second.invoke(Command(resume=True), cfg("task-7"))
    assert results(out)[-1]["status"] == "completed" and connect().get("Book", "B002")["status"] == "대출중"
    saver.conn.close()


def test_repeated_execution_changes_once(db_url, connect):
    """재개하면 멈춘 노드가 처음부터 다시 돈다. 같은 실행이 다시 호출돼도 한 번만 반영된다"""
    tools = OntologyTools(LIBRARY, actor=AI, today=TODAY)
    run = {"action": "lend_book", "target": "B002", "params": {"member": "M001"}}
    tools.call("task-9", "get_object", {"object_type": "Book", "id": "B002"})
    assert [tools.call("task-9", "run_action", run)["status"] for _ in range(3)] == ["completed", "replayed", "replayed"]
    c = connect()
    assert len(engine_rows(c, "action_log")) == 1 and c.objects("Loan").where(book_id="B002", returned_at=None).count() == 1
    other = tools.call("task-10", "run_action", run)                                  # 다른 업무는 다시 읽어야 한다
    assert other["status"] == "read_first"


def test_approval_does_not_block_the_graph(db_url, connect):
    graph, _ = agent([tool("get_object", object_type="Book", id="B004"),
                      tool("run_action", action="lend_book", target="B004", params={"member": "M003"}),
                      say("사서의 승인을 기다립니다.")], confirm=False)
    out = graph.invoke(ASK, cfg())
    last = results(out)[-1]
    assert pending(out) == [] and last["status"] == "approval_required" and out["messages"][-1].content.startswith("사서")
    c = connect()
    [req] = c.actions.pending_approvals()
    assert str(req["approval_id"]) == last["approval_id"] and c.get("Book", "B004")["status"] == "대출가능"
    assert c.actions.approval(last["approval_id"])["status"] == "pending"
    assert c.actions.decide(str(req["approval_id"]), LIBRARIAN).status == "completed"
    assert c.actions.approval(last["approval_id"])["status"] == "approved" and c.actions.approval("none") is None


def test_langchain_tools(db_url, connect):
    tools = {t.name: t for t in tools_for(LIBRARY, actor=AI, today=TODAY)}
    assert set(tools) == {"find_objects", "get_object", "call_function", "list_actions", "check_action", "run_action"}
    assert tools["find_objects"].tool_call_schema["required"] == ["object_type"]
    found = json.loads(tools["find_objects"].invoke(
        {"object_type": "Book", "where": [{"field": "status", "op": "eq", "value": "대출가능"}]}, cfg("task-t")))
    assert found["status"] == "ok" and found["count"] == 3
    with pytest.raises(ValueError, match="thread_id"):                                # 업무 ID 는 꼭 있어야 한다
        tools["get_object"].invoke({"object_type": "Book", "id": "B001"})
    per_action = {t.name for t in tools_for(LIBRARY, actor=AI, today=TODAY, style="per_action")}
    assert "lend_book" in per_action and "run_action" not in per_action
    with pytest.raises(ValueError, match="agent"):
        tools_for(LIBRARY, actor=MEMBER)


def test_without_checkpointer_and_step_limit(db_url, connect):
    graph, _ = agent([READ, LEND, say("빌려줬습니다.")], checkpointer=None)
    out = graph.invoke(ASK)                                                           # thread_id 없이 한 번 실행
    assert results(out)[-1]["status"] == "completed" and len(out["task_id"]) == 8
    looping, _ = agent([tool("get_object", object_type="Book", id=f"B00{i}") for i in range(1, 6)], max_steps=3)
    out = looping.invoke(ASK, cfg("task-loop"))
    assert "한도" in out["messages"][-1].content and len(results(out)) == 3


def test_workflow_example_waits_for_approval(db_url, connect):
    """examples/library/loan_requests.py — LLM 없이 도는 업무 그래프"""
    import importlib.util
    import sys

    spec = importlib.util.spec_from_file_location("loan_requests", LIBRARY.parent / "loan_requests.py")
    example = importlib.util.module_from_spec(spec)
    sys.modules["loan_requests"] = example                  # 타입 힌트를 풀 때 모듈을 찾는다
    spec.loader.exec_module(example)
    graph = example.build(LIBRARY, today=TODAY, checkpointer=InMemorySaver())
    requests = [{"member": "M003", "book": "B003"}, {"member": "M003", "book": "B001"}, {"member": "M004", "book": "B004"}]
    out = graph.invoke({"requests": requests}, cfg("loans-1"))
    [ask] = pending(out)
    assert ask["type"] == "approval_wait" and len(ask["approval_ids"]) == 1
    assert [r["status"] for r in out["results"]] == ["completed", "rejected", "approval_required"]
    out = graph.invoke(Command(resume=True), cfg("loans-1"))                          # 아직 승인 전이면 다시 기다린다
    assert pending(out) and "report" not in out
    c = connect()
    assert c.actions.decide(ask["approval_ids"][0], LIBRARIAN).status == "completed"
    out = graph.invoke(Command(resume=True), cfg("loans-1"))
    assert pending(out) == [] and out["report"]["counts"] == {"completed": 2, "rejected": 1}
    assert c.get("Book", "B004")["status"] == "대출중" and len(out["results"]) == 3     # 재개해도 다시 처리하지 않았다
    assert len([r for r in engine_rows(c, "action_log") if r["status"] == "completed"]) == 2


def test_chat_example(db_url, connect):
    """examples/library/agent_chat.py — 확인을 받아 가며 요청 하나를 끝까지 처리한다"""
    import importlib.util
    import sys

    spec = importlib.util.spec_from_file_location("agent_chat", LIBRARY.parent / "agent_chat.py")
    example = importlib.util.module_from_spec(spec)
    sys.modules["agent_chat"] = example
    spec.loader.exec_module(example)
    shown = []
    graph, _ = agent([READ, LEND, say("빌려줬습니다.")], confirm=True)
    answer = example.converse(graph, "B002 를 빌려줘", cfg("chat-1"), lambda ask: shown.append(ask) or True)
    assert answer == "빌려줬습니다." and len(shown) == 1 and connect().get("Book", "B002")["status"] == "대출중"
    with OntologyTools(LIBRARY, actor=AI, today=TODAY).session("chat-1") as s:
        assert s.confirmations[0]["by"] == example.USER
