"""HTTP API: 인증 · 범위(scope) · 상태 코드 · 정책 적용"""

from __future__ import annotations

from contextlib import nullcontext
from decimal import Decimal

import pytest
from conftest import AI, LIBRARIAN, LIBRARIAN2, LIBRARY, MEMBER, TODAY, engine_rows

pytest.importorskip("fastapi")
pytest.importorskip("httpx")
pytest.importorskip("jwt")

from fastapi.testclient import TestClient  # noqa: E402

from minionto.api import Served, create_app  # noqa: E402
from minionto.auth import JwtAuth  # noqa: E402

P = "/v1/ontologies/library"
KEYS = {"k-lib": LIBRARIAN, "k-lib2": LIBRARIAN2, "k-mem": MEMBER, "k-ai": AI}


def H(key: str, **extra) -> dict:
    return {"Authorization": f"Bearer {key}", **extra}


@pytest.fixture
def api(onto):
    app = create_app([Served.from_file(LIBRARY)], api_keys=KEYS, today=TODAY, connect=lambda s: nullcontext(onto))
    return TestClient(app)


def test_authentication(api):
    assert api.get("/health").json() == {"status": "ok", "ontologies": ["library"]}
    assert api.get(f"{P}/objects/Book/B001").status_code == 401
    assert api.get(f"{P}/objects/Book/B001", headers=H("wrong")).status_code == 401
    assert api.get("/v1/ontologies/payroll/objects/Book/B001", headers=H("k-lib")).status_code == 404
    [listed] = api.get("/v1/ontologies", headers=H("k-lib")).json()
    assert (listed["name"], listed["version"], listed["origin"]) == ("library", "0.2.0", "file") and len(listed["checksum"]) == 64


def test_metadata_describes_the_caller(api):
    meta = api.get(P, headers=H("k-ai")).json()
    assert set(meta["object_types"]) == {"Member", "Book", "Loan", "Tag", "Notice"}
    you = meta["you"]
    assert you["actor"] == AI and you["auth"] == "api_key" and you["hidden_properties"] == {"Member": ["phone"]}
    assert list(api.get(P, headers=H("k-mem")).json()["you"]["row_policies"]) == ["own_records"]


def test_search_and_aggregate(api):
    r = api.post(f"{P}/objects/Loan/search", headers=H("k-lib"), json={
        "where": [{"field": "returned_at", "op": "is_null"}], "order_by": ["-loan_id"],
        "select": ["loan_id", "member.name", "book.title"]})
    assert r.status_code == 200 and r.json()["total"] == 2
    assert r.json()["data"][0] == {"loan_id": "L000002", "member.name": "김하늘", "book.title": "별의 일생"}
    r = api.post(f"{P}/objects/Member/search", headers=H("k-lib"), json={
        "where": [{"field": "member_id", "op": "eq", "value": "M001"}], "steps": [{"pivot": "loans"}, {"pivot": "book"}],
        "order_by": ["book_id"], "limit": 1, "offset": 1})
    assert r.json()["object_type"] == "Book" and r.json()["total"] == 2 and [b["book_id"] for b in r.json()["data"]] == ["B005"]
    r = api.post(f"{P}/objects/Book/aggregate", headers=H("k-lib"),
                 json={"count_by": ["category"], "metrics": {"total": ["sum", "price"], "n": ["count"]}})
    assert r.json()["groups"][0] == {"category": "기술", "count": 3} and r.json()["metrics"]["n"] == 8
    assert Decimal(r.json()["metrics"]["total"]) == Decimal("611500.50")       # SQLite 는 끝의 0 을 보존하지 않는다
    assert api.post(f"{P}/objects/Book/aggregate", headers=H("k-lib"), json={}).json()["count"] == 8
    assert api.post(f"{P}/objects/Book/search", headers=H("k-lib"), json={"where": [{"field": "colour", "op": "eq", "value": 1}]}).status_code == 400
    assert api.post(f"{P}/objects/Book/search", headers=H("k-lib"), json={"limit": 100000}).status_code == 422
    assert api.post(f"{P}/objects/Magazine/search", headers=H("k-lib"), json={}).status_code == 404


def test_policies_apply_to_every_endpoint(api, onto):
    r = api.post(f"{P}/objects/Member/search", headers=H("k-ai"), json={"order_by": ["member_id"]})
    assert r.json()["hidden"] == ["phone"] and all("phone" not in m for m in r.json()["data"])
    assert api.post(f"{P}/objects/Member/search", headers=H("k-ai"),
                    json={"where": [{"field": "phone", "op": "not_null"}]}).status_code == 403
    assert api.post(f"{P}/objects/Member/search", headers=H("k-mem"), json={}).json()["total"] == 1
    # 범위 밖 객체는 '없다'와 똑같이 404 — 그리고 판단 기록이 남는다
    assert api.get(f"{P}/objects/Member/M002", headers=H("k-mem")).json() == {"detail": "Member(M002) 를 찾을 수 없습니다"}
    assert api.get(f"{P}/objects/Member/M999", headers=H("k-mem")).status_code == 404
    deny = [r for r in engine_rows(onto, "policy_decisions") if r["kind"] == "row"]
    assert len(deny) == 1 and deny[0]["target_pk"] == "M002" and deny[0]["policy"] == "own_records"
    r = api.get(f"{P}/objects/Loan/L000002", headers=H("k-mem")).json()
    assert r["properties"]["due_date"] == "2027-01-24" and r["links"] == ["book", "member"]
    assert api.get(f"{P}/objects/Loan/L000002/links/book", headers=H("k-mem")).json()["data"]["label"] == "별의 일생"
    assert api.get(f"{P}/objects/Book/B001/links/loans", headers=H("k-mem")).json()["total"] == 0
    assert api.get(f"{P}/objects/Book/B001/links/loans", headers=H("k-lib")).json()["total"] == 1
    assert api.get(f"{P}/objects/Book/B001/links/shelf", headers=H("k-lib")).status_code == 404
    assert api.post(f"{P}/functions/member_summary", headers=H("k-mem"), json={"args": {"member": "M002"}}).status_code == 403


def test_functions(api):
    r = api.post(f"{P}/functions/member_summary", headers=H("k-lib"), json={"args": {"member": "M002"}})
    assert r.json() == {"function": "member_summary", "result": {"open": 1, "overdue": 1, "remaining": 0}}
    r = api.post(f"{P}/functions/open_loans", headers=H("k-lib"), json={"args": {"member": "M001"}})
    assert [o["pk"] for o in r.json()["result"]] == ["L000002"]
    assert api.post(f"{P}/functions/can_borrow", headers=H("k-lib"), json={"args": {}}).status_code == 422
    assert api.post(f"{P}/functions/nope", headers=H("k-lib"), json={}).status_code == 404


def apply(api, key, action, target, params=None, **kw):
    headers = H(key, **({"Idempotency-Key": kw.pop("idem")} if "idem" in kw else {}))
    return api.post(f"{P}/actions/{action}/apply", headers=headers, json={"target": target, "params": params or {}, **kw})


def test_action_status_codes(api, onto):
    assert apply(api, "k-lib", "lend_book", "B002", {"member": "M001"}, dry_run=True).json()["dry_run"] is True
    assert onto.get("Book", "B002").status == "대출가능"
    assert apply(api, "k-lib", "lend_book", "B002", {"member": "M001"}).status_code == 200
    assert apply(api, "k-lib", "lend_book", "B002", {"member": "M003"}).status_code == 409        # rejected
    assert apply(api, "k-ai", "return_book", "B002").status_code == 403                          # denied
    assert apply(api, "k-lib", "lend_book", "B999", {"member": "M003"}).status_code == 422        # invalid
    assert apply(api, "k-lib", "burn_book", "B002").status_code == 404
    r = apply(api, "k-lib", "change_loan_limit", "M001", {"max_loans": 5}, expect={"max_loans": 9})
    assert r.status_code == 409 and "그사이 바뀌었습니다" in r.json()["messages"][0]
    r = api.get(f"{P}/actions/lend_book/candidates", headers=H("k-lib")).json()
    assert r["total"] == 2 and [d["pk"] for d in r["data"]] == ["B003", "B004"]
    r = api.get(f"{P}/objects/Book/B002/actions", headers=H("k-lib")).json()
    assert r["state"]["value"] == "대출중" and {a["action"]: a["status"] for a in r["actions"]}["return_book"] == "ready"
    [h] = api.get(f"{P}/objects/Book/B002/history", headers=H("k-lib")).json()["data"]
    assert (h["from_state"], h["to_state"], h["actor_id"]) == ("대출가능", "대출중", "U001")


def test_idempotency_header(api, onto):
    first = apply(api, "k-lib", "lend_book", "B002", {"member": "M001"}, idem="a1")
    again = apply(api, "k-lib", "lend_book", "B002", {"member": "M001"}, idem="a1")
    assert first.status_code == again.status_code == 200 and "idempotent-replayed" not in first.headers
    assert again.headers["idempotent-replayed"] == "true" and again.json()["execution_id"] == first.json()["execution_id"]
    assert apply(api, "k-lib", "lend_book", "B003", {"member": "M003"}, idem="a1").status_code == 422
    assert onto.objects("Loan").count() == 6


def test_approval_over_http(api, onto):
    r = apply(api, "k-ai", "lend_book", "B004", {"member": "M001"})
    assert r.status_code == 202 and r.json()["status"] == "approval_required"
    aid = r.json()["approval_id"]
    [p] = api.get(f"{P}/approvals", headers=H("k-lib")).json()["data"]
    assert p["approval_id"] == aid and p["target_pk"] == "B004" and len(p["preview"]) == 2
    assert api.get(f"{P}/approvals", headers=H("k-ai")).json()["data"] == []
    assert api.post(f"{P}/approvals/{aid}/decide", headers=H("k-ai"), json={}).status_code == 403
    assert api.post(f"{P}/approvals/not-a-uuid/decide", headers=H("k-lib"), json={}).status_code == 404
    done = api.post(f"{P}/approvals/{aid}/decide", headers=H("k-lib"), json={"comment": "확인"})
    assert done.status_code == 200 and done.json()["changes"][1]["pk"] == "L000006"
    assert api.post(f"{P}/approvals/{aid}/decide", headers=H("k-lib2"), json={}).status_code == 409
    assert onto.get("Book", "B004").status == "대출중"


def test_token_scopes(onto):
    auth = JwtAuth()
    app = create_app([Served.from_file(LIBRARY)], auth=auth, today=TODAY, connect=lambda s: nullcontext(onto))
    api = TestClient(app)
    read_only = auth.issue(sub="agent-01", role="AI비서", actor_type="agent", scopes=["objects:read"])
    assert api.get(f"{P}/objects/Book/B002", headers=H(read_only)).status_code == 200
    r = apply(api, read_only, "lend_book", "B002", {"member": "M003"})
    assert r.status_code == 403 and "actions:apply" in r.json()["detail"]
    assert onto.get("Book", "B002").status == "대출가능"
    [d] = [x for x in engine_rows(onto, "policy_decisions") if x["kind"] == "scope"]
    assert d["decision"] == "deny" and d["detail"]["scope"] == "actions:apply" and d["actor"]["id"] == "agent-01"
    meta = api.get(P, headers=H(read_only)).json()["you"]
    assert meta["scopes"] == ["objects:read"] and meta["auth"] == "jwt" and meta["expires_at"]
    full = auth.issue(sub="agent-01", role="AI비서", actor_type="agent", scopes=["objects:read", "actions:apply"])
    assert apply(api, full, "lend_book", "B002", {"member": "M003"}).status_code == 200
    log = engine_rows(onto, "action_log")[-1]
    assert log["actor"]["id"] == "agent-01" and log["actor"].get("token_id")          # 어느 토큰으로 했는지 남는다
