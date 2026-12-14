"""에이전트 예제 — 터미널에서 도서관 업무를 시킨다 (LangGraph)

    pip install "minionto[langgraph]" langchain-openai         # 또는 langchain-anthropic
    export LIBRARY_DATABASE_URL=sqlite:///library.db
    export OPENAI_API_KEY=...                                  # 또는 ANTHROPIC_API_KEY
    export OPENAI_BASE_URL=... OPENAI_MODEL=...                # OpenAI 호환 서버를 쓸 때
    python examples/library/agent_chat.py

에이전트는 AI비서 역할로 일한다. 무엇을 바꾸기 전에는 바뀔 내용을 보여 주고 물어본다(확인 모드).
희귀본 대출처럼 정의에 승인이 걸린 일은 승인 요청만 만들고, 사서가 따로 승인한다:

    minionto approvals list examples/library/ontology.yaml
    minionto approvals decide examples/library/ontology.yaml <승인ID> --actor U001,사서,human
"""

from __future__ import annotations

import os
import uuid
from pathlib import Path
from typing import Any, Callable

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command

from minionto.langgraph import build_agent, pending

ONTOLOGY = Path(__file__).with_name("ontology.yaml")
AGENT = {"id": "agent-01", "role": "AI비서", "type": "agent"}
USER = {"id": "U001", "role": "사서", "type": "human"}            # 화면 앞에서 확인하는 사람


def converse(agent: Any, text: str, config: dict, confirm: Callable[[dict], bool]) -> str:
    """요청 하나를 끝까지 처리한다. 확인이 필요하면 confirm(미리보기) 에게 묻고 이어 간다"""
    out = agent.invoke({"messages": [("user", text)]}, config)
    while asks := pending(out):
        out = agent.invoke(Command(resume={"approve": confirm(asks[0]), "by": USER}), config)
    return out["messages"][-1].content


def ask_in_terminal(preview: dict) -> bool:
    print("\n실행하려는 변경:")
    for c in preview["changes"]:
        detail = c.get("changed") or c.get("values") or {}
        print(f"  {c['op']} {c['object_type']}({c['pk']}) " + ", ".join(f"{k}: {v}" for k, v in detail.items()))
    return input("실행할까요? [y/N] ").strip().lower() == "y"


def default_model():
    if os.getenv("ANTHROPIC_API_KEY"):
        from langchain_anthropic import ChatAnthropic
        return ChatAnthropic(model=os.getenv("ANTHROPIC_MODEL", "claude-sonnet-5-5"))
    from langchain_openai import ChatOpenAI
    # Chat Completions 로 고정한다 — OPENAI_BASE_URL 로 붙인 호환 서버에서도 돈다
    return ChatOpenAI(model=os.getenv("OPENAI_MODEL", "gpt-6.1-terra"), use_responses_api=False)


if __name__ == "__main__":
    graph = build_agent(ONTOLOGY, default_model(), actor=AGENT, checkpointer=InMemorySaver(), confirm=True)
    cfg = {"configurable": {"thread_id": f"chat-{uuid.uuid4().hex[:6]}"}}    # 대화 하나 = 업무 하나
    print("무엇을 도와드릴까요? (끝내려면 빈 줄)")
    while line := input("> ").strip():
        print(converse(graph, line, cfg, ask_in_terminal))
