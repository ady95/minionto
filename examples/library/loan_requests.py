"""업무 그래프 예제 — 대출 신청을 한꺼번에 처리한다 (LangGraph, LLM 없음)

    처리(process) → … 신청마다 반복 … → 승인 대기(wait_approval, 멈춤·재개) → 보고(report)

누가 무엇을 정하는가.
- 그래프(이 파일): 순서와 반복, 언제 멈추고 언제 끝내는지.
- 온톨로지(엔진): 빌려줄 수 있는지(권한·실행 조건·상태 전이), 승인이 필요한지, 이미 처리한 신청인지.

도구는 에이전트와 같은 것을 쓴다(OntologyTools). 그래서 읽은 값으로 실행하는 규칙과 업무 단위 멱등 키가
그대로 적용된다 — 그래프가 중간에 죽었다 다시 돌아도 같은 신청이 두 번 처리되지 않는다.
승인 결과는 재개할 때 넘겨받은 값이 아니라 엔진의 승인 기록에서 읽는다.

    pip install "minionto[langgraph]"
    export LIBRARY_DATABASE_URL=sqlite:///library.db
    python examples/library/loan_requests.py
"""

from __future__ import annotations

import operator
from pathlib import Path
from typing import Annotated, Any, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.types import interrupt

from minionto.langgraph import OntologyTools, pending

ONTOLOGY = Path(__file__).with_name("ontology.yaml")
AGENT = {"id": "agent-01", "role": "AI비서", "type": "agent"}


class State(TypedDict, total=False):
    requests: list[dict]                               # [{member, book}]
    cursor: int                                        # 다음에 처리할 신청의 위치
    results: Annotated[list[dict], operator.add]       # 신청마다 한 줄 (덧붙이기만)
    report: dict


def build(source: Any = ONTOLOGY, *, checkpointer: Any = None, **kw: Any):
    onto = source if isinstance(source, OntologyTools) else OntologyTools(source, actor=AGENT, **kw)

    def process(state: State, config) -> dict:
        req = state["requests"][state.get("cursor", 0)]
        onto.call(config, "get_object", {"object_type": "Book", "id": req["book"]})      # 읽고 나서 실행한다
        out = onto.call(config, "run_action", {"action": "lend_book", "target": req["book"],
                                              "params": {"member": req["member"]}})
        return {"cursor": state.get("cursor", 0) + 1,
                "results": [{**req, "status": out["status"], "messages": out.get("messages", []),
                             "approval_id": out.get("approval_id")}]}

    def more(state: State) -> str:
        return "process" if state.get("cursor", 0) < len(state["requests"]) else "wait_approval"

    def approvals(state: State) -> dict[str, str]:
        """승인 요청의 지금 상태를 엔진에서 읽는다"""
        with onto.client() as c:
            return {r["approval_id"]: c.actions.approval(r["approval_id"])["status"]
                    for r in state.get("results", []) if r.get("approval_id")}

    def wait_approval(state: State) -> dict:
        waiting = [k for k, v in approvals(state).items() if v == "pending"]
        if waiting:
            interrupt({"type": "approval_wait", "approval_ids": waiting,
                       "message": f"승인 대기 {len(waiting)}건. 승인·반려가 끝나면 재개하세요."})
        return {}

    def still_waiting(state: State) -> str:
        return "wait_approval" if "pending" in approvals(state).values() else "report"

    def report(state: State) -> dict:
        decided = approvals(state)
        rows = [{**r, "status": {"approved": "completed"}.get(decided.get(r["approval_id"]), decided.get(r["approval_id"]))
                 if r.get("approval_id") else r["status"]} for r in state.get("results", [])]
        counts: dict[str, int] = {}
        for r in rows:
            counts[r["status"]] = counts.get(r["status"], 0) + 1
        return {"report": {"counts": counts, "rows": rows}}

    g = StateGraph(State)
    g.add_node("process", process)
    g.add_node("wait_approval", wait_approval)
    g.add_node("report", report)
    g.add_edge(START, "process")
    g.add_conditional_edges("process", more, ["process", "wait_approval"])
    g.add_conditional_edges("wait_approval", still_waiting, ["wait_approval", "report"])
    g.add_edge("report", END)
    return g.compile(checkpointer=checkpointer)


if __name__ == "__main__":
    import uuid

    from langgraph.checkpoint.memory import InMemorySaver

    graph = build(checkpointer=InMemorySaver())
    cfg = {"configurable": {"thread_id": f"loans-{uuid.uuid4().hex[:6]}"}}
    out = graph.invoke({"requests": [{"member": "M003", "book": "B003"},      # 빌려줄 수 있다
                                     {"member": "M003", "book": "B001"},      # 이미 대출 중이다
                                     {"member": "M004", "book": "B004"}]},    # 희귀본 — 사서의 승인이 필요하다
                       cfg)
    for ask in pending(out):
        print(ask["message"], ask["approval_ids"])
        print("  → minionto approvals decide examples/library/ontology.yaml <승인ID> --actor U001,사서,human")
        print("  → 그 뒤 같은 thread_id 로 graph.invoke(Command(resume=True), cfg)")
    for row in out.get("results", []):
        print(f"{row['member']} ← {row['book']}: {row['status']} {' / '.join(row['messages'])}")
