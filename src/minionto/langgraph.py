"""LangGraph 연동 — 온톨로지 도구를 LangGraph 에이전트와 업무 그래프에서 쓴다

    pip install "minionto[langgraph]" langchain-anthropic        # 모델 패키지는 직접 고른다

    from minionto.langgraph import build_agent
    agent = build_agent("examples/library/ontology.yaml", model,
                        actor={"id": "agent-01", "role": "AI비서", "type": "agent"},
                        checkpointer=saver, confirm=True)
    cfg = {"configurable": {"thread_id": "task-0142"}}
    out = agent.invoke({"messages": [("user", "김하늘 회원에게 B002 를 빌려줘")]}, cfg)
    if pending(out):                                              # 확인 모드: 미리보기를 보여 주고 멈춘다
        out = agent.invoke(Command(resume={"approve": True, "by": librarian}), cfg)

무엇이 어디에 있는가.

- 실행자는 그래프를 만들 때 코드가 정한다. 모델은 실행자를 고르지 못한다 (도구 인자에 없다).
- 업무 ID = thread_id = 도구 세션 키. 대화 기록은 LangGraph 체크포인터에, 읽은 상태·멱등 키·확인 대기는
  엔진의 세션 저장소(DB)에 둔다. 그래프를 과거 시점으로 되돌려 다시 돌려도 멱등 키 기록은 되돌아가지 않는다.
- 도구 호출 하나 = DB 연결 하나 (SessionRunner). 도구가 여러 스레드에서 불려도 연결이 겹치지 않는다.
- 확인(confirm)은 interrupt 로 멈추고 같은 사용자가 Command(resume=…) 로 재개한다.
  승인(approval)은 멈추지 않는다 — 다른 사람이 나중에 결정하므로, approval_required 를 그대로 돌려준다.
- LangGraph 는 재개할 때 멈춘 노드를 처음부터 다시 실행한다. 같은 실행이 다시 호출돼도 업무 단위 멱등 키로
  한 번만 반영된다.

SQLite 를 쓸 때 체크포인터는 업무 DB 와 다른 파일에 둔다 (쓰기가 한 번에 하나라 서로 기다리게 된다).
"""

from __future__ import annotations

import json
import uuid
from pathlib import Path
from typing import Any

from langchain_core.messages import AIMessage, SystemMessage, ToolMessage
from langchain_core.runnables import RunnableConfig
from langchain_core.tools import StructuredTool
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.types import interrupt

from .agent import NEXT, SessionRunner
from .objects import OntologyClient

GUIDELINES = """너는 업무 보조 AI 에이전트다. 온톨로지 도구로만 일한다. 어떤 업무인지는 아래 온톨로지 설명을 본다.
- 데이터는 도구로 확인하고 추측하지 않는다. 도구 결과에 없는 값을 지어내지 않는다.
- 무엇을 바꾸기 전에는 get_object 로 대상을 읽고, check_action 이나 list_actions 로 지금 할 수 있는지 확인한다.
- 도구 결과의 next_step 을 따른다. 권한이 없거나 규칙상 안 되는 일은 우회하지 말고 이유를 설명한다.
- 사용자에게는 한국어로 짧게, 무엇을 했고 무엇이 남았는지 답한다."""


class AgentState(MessagesState, total=False):
    task_id: str                # thread_id 가 없을 때(체크포인터 없이 한 번 실행) 쓰는 업무 ID


def task_of(config: RunnableConfig | None, state: dict | None = None) -> str:
    """이 실행의 업무 ID — thread_id, 없으면 상태의 task_id"""
    key = ((config or {}).get("configurable") or {}).get("thread_id") or (state or {}).get("task_id")
    if not key:
        raise ValueError("업무 ID 가 없습니다. config 에 {'configurable': {'thread_id': '<업무 ID>'}} 를 주세요")
    return str(key)


def _answer(value: Any) -> tuple[bool, dict | None]:
    """재개 값 → (허락 여부, 확인한 사람). True/False 또는 {"approve": bool, "by": {...}}"""
    if isinstance(value, dict):
        return bool(value.get("approve")), value.get("by")
    return bool(value), None


class OntologyTools:
    """한 실행자의 온톨로지 도구 — 그래프 노드와 LangChain 도구가 함께 쓴다

        onto = OntologyTools("examples/library/ontology.yaml", actor=AI)
        def lend(state, config):
            onto.call(config, "get_object", {"object_type": "Book", "id": state["book"]})
            return {"result": onto.call(config, "run_action", {"action": "lend_book", ...})}

    source: 정의 파일 경로 · OntologyClient(테스트, 바깥 트랜잭션) · SessionRunner
    confirm: True 면 실행 전에 미리보기를 만들고 사람의 확인을 기다린다 (call 이 interrupt 로 멈춘다)
    """

    def __init__(self, source: str | Path | OntologyClient | SessionRunner, *, actor: dict, url: str | None = None,
                 today: Any = None, confirm: bool = False, style: str = "generic", **session_kw: Any):
        if actor.get("type") != "agent":
            raise ValueError("에이전트 도구는 actor_type 이 agent 인 실행자용입니다")
        if isinstance(source, SessionRunner):
            self.runner = source
        elif isinstance(source, OntologyClient):
            self.runner = SessionRunner(client=source, confirm=confirm, **session_kw)
        else:
            self.runner = SessionRunner(source, url=url, today=today, confirm=confirm, **session_kw)
        self.actor, self.style = dict(actor), style

    # ------------------------------------------------------------------ 실행
    def call(self, config: RunnableConfig | str, name: str, args: dict | str | None = None) -> dict:
        """도구 하나를 실행한다. 예외를 던지지 않는다 — 결과에 status · messages · next_step 이 있다.
        확인이 필요한 실행이면 interrupt 로 멈추고, 재개 값에 따라 실행하거나 그만둔다."""
        key = config if isinstance(config, str) else task_of(config)
        out = self.runner.call(key, self.actor, name, args)
        if out.get("status") != "confirmation_required":
            return out
        approve, by = _answer(interrupt({
            "type": "confirmation", "task_id": key, "actor": self.actor["id"], "tool": name,
            "args": args,
            "token": out["token"], "changes": out.get("changes", []),
            "message": "아래 변경을 실행할까요? Command(resume={'approve': True, 'by': <확인한 사람>}) 로 답합니다."}))
        return self.runner.confirm(key, self.actor, out["token"], approve=approve, by=by)

    def session(self, config: RunnableConfig | str):
        """세션을 직접 다룰 때 (읽은 상태·호출 기록 보기): with onto.session(config) as s: ..."""
        return self.runner.session(config if isinstance(config, str) else task_of(config), self.actor)

    def client(self):
        """엔진을 직접 쓸 때 (승인 기록 읽기 등): with onto.client() as c: ..."""
        return self.runner.client()

    # ------------------------------------------------------------------ 모델에게 줄 것
    def schemas(self) -> list[dict]:
        """OpenAI 호환 도구 정의 — model.bind_tools(onto.schemas())"""
        return self.runner.tools(self.actor, self.style)

    def context_text(self) -> str:
        return self.runner.context_text(self.actor)

    def system_prompt(self) -> str:
        return GUIDELINES + "\n\n# 온톨로지\n" + self.context_text()

    def as_tools(self) -> list[StructuredTool]:
        """LangChain 도구 목록 — 직접 만든 그래프나 ToolNode 에 넣을 때. 업무 ID 는 실행 설정의 thread_id"""
        def make(spec: dict) -> StructuredTool:
            name = spec["name"]

            def run(config: RunnableConfig, **kwargs: Any) -> str:
                return json.dumps(self.call(config, name, kwargs), ensure_ascii=False)

            return StructuredTool.from_function(func=run, name=name, description=spec["description"],
                                                args_schema=spec["parameters"])
        return [make(t["function"]) for t in self.schemas()]


def tools_for(source: str | Path | OntologyClient | SessionRunner, *, actor: dict, **kw: Any) -> list[StructuredTool]:
    """정의 파일 → LangChain 도구 목록 (OntologyTools(...).as_tools())"""
    return OntologyTools(source, actor=actor, **kw).as_tools()


def build_agent(source: str | Path | OntologyClient | SessionRunner | OntologyTools, model: Any, *,
                actor: dict | None = None, checkpointer: Any = None, confirm: bool = False,
                style: str = "generic", system_prompt: str | None = None, max_steps: int = 12,
                **kw: Any):
    """모델 → 도구 → 모델 … 로 도는 에이전트 그래프 (컴파일된 그래프를 돌려준다)

    model: 도구 호출을 지원하는 LangChain 채팅 모델 (bind_tools 가 있는 것)
    confirm: True 면 Action 을 실행하기 전에 interrupt 로 멈춘다
    max_steps: 모델을 부르는 최대 횟수. 넘으면 지금까지의 결과로 끝낸다
    """
    onto = source if isinstance(source, OntologyTools) else OntologyTools(
        source, actor=actor or {}, confirm=confirm, style=style, **kw)
    bound = model.bind_tools(onto.schemas())
    prompt = system_prompt                                   # 처음 쓸 때 만든다 (DB 를 읽는다)

    def call_model(state: AgentState, config: RunnableConfig) -> dict:
        nonlocal prompt
        if prompt is None:
            prompt = onto.system_prompt()
        update: dict[str, Any] = {}
        if not (config.get("configurable") or {}).get("thread_id") and not state.get("task_id"):
            update["task_id"] = uuid.uuid4().hex[:8]
        asked = sum(isinstance(m, AIMessage) for m in state["messages"])
        if asked >= max_steps:
            return update | {"messages": [AIMessage(content=f"모델 호출 한도({max_steps}회)를 넘어 여기서 멈춥니다.")]}
        reply = bound.invoke([SystemMessage(content=prompt), *state["messages"]], config)
        return update | {"messages": [reply]}

    def call_tools(state: AgentState, config: RunnableConfig) -> dict:
        key = task_of(config, state)
        out = []
        for tc in state["messages"][-1].tool_calls:          # 차례대로 — 읽고 나서 실행하는 순서를 지킨다
            result = onto.call(key, tc["name"], tc["args"])
            out.append(ToolMessage(content=json.dumps(result, ensure_ascii=False), tool_call_id=tc["id"],
                                   name=tc["name"], status="success" if result.get("status") in _FINE else "error"))
        return {"messages": out}

    def after_model(state: AgentState) -> str:
        last = state["messages"][-1]
        return "tools" if getattr(last, "tool_calls", None) else END

    g = StateGraph(AgentState)
    g.add_node("model", call_model)
    g.add_node("tools", call_tools)
    g.add_edge(START, "model")
    g.add_conditional_edges("model", after_model, {"tools": "tools", END: END})
    g.add_edge("tools", "model")
    return g.compile(checkpointer=checkpointer)


# 업무상 정상적으로 끝난 결과 (승인 대기·입력 필요 포함) — 그 밖은 모델에게 오류로 표시한다
_FINE = {"ok", "ready", "preview", "completed", "replayed", "approval_required", "needs_input"}
assert _FINE <= set(NEXT)


def pending(result: dict) -> list[dict]:
    """invoke 결과에서 사람의 답을 기다리는 것 (확인 요청 등). 없으면 빈 목록"""
    return [i.value for i in result.get("__interrupt__", [])]


def sqlite_saver(path: str | Path):
    """SQLite 체크포인터 (langgraph-checkpoint-sqlite 필요). 업무 DB 와 다른 파일을 주세요"""
    import sqlite3

    from langgraph.checkpoint.sqlite import SqliteSaver
    saver = SqliteSaver(sqlite3.connect(str(path), check_same_thread=False))
    saver.setup()
    return saver


__all__ = ["AgentState", "GUIDELINES", "OntologyTools", "build_agent", "pending", "sqlite_saver",
           "task_of", "tools_for"]
