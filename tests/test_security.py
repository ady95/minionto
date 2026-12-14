"""보안: 행 정책 · 속성 정책 · 판단 기록 · 토큰"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest
from conftest import AI, LIBRARIAN, MEMBER, engine_rows

from minionto.policy import PolicyError


def test_row_policy_limits_what_a_member_sees(onto):
    assert [o.pk for o in onto.objects("Member").secure(MEMBER)] == ["M001"]
    loans = onto.objects("Loan").secure(MEMBER).order_by("loan_id")
    assert [o.pk for o in loans] == ["L000002", "L000003"]
    assert '''"t0"."member_id" = 'M001\'''' in loans.sql()
    assert onto.objects("Loan").secure(LIBRARIAN).count() == 5        # 정책 대상이 아닌 역할
    assert onto.objects("Book").secure(MEMBER).count() == 8           # 정책이 없는 타입
    assert onto.get("Member", "M002", actor=MEMBER) is None and onto.get("Member", "M001", actor=MEMBER).pk == "M001"


def test_row_policy_follows_links(onto):
    """링크를 건너가도, 집계해도 같은 범위다"""
    book = onto.get("Book", "B001", actor=MEMBER)                     # 다른 회원이 빌린 책
    assert book.loans.count() == 0
    assert onto.objects("Loan").secure(MEMBER).count_by("member.name") == [{"member.name": "김하늘", "count": 2}]
    assert onto.objects("Book").secure(MEMBER).where(book_id="B001").pivot("loans").pivot("member").count() == 0


def test_property_policy_hides_values(onto):
    seen = onto.objects("Member").secure(AI).order_by("member_id").first()
    assert "phone" not in seen.to_dict() and "phone" in seen.restricted
    assert "phone" in onto.objects("Member").secure(LIBRARIAN).first().to_dict()
    with pytest.raises(PolicyError, match="contact_info"):
        onto.objects("Member").secure(AI).where({"field": "phone", "op": "not_null"}).all()
    with pytest.raises(PolicyError):
        onto.objects("Member").secure(AI).order_by("phone").all()
    with pytest.raises(PolicyError):
        onto.objects("Loan").secure(AI).rows("loan_id", "member.phone")
    with pytest.raises(PolicyError):
        onto.objects("Member").secure(AI).count_by("phone")
    assert onto.policy.hidden("Member", AI) and not onto.policy.hidden("Member", LIBRARIAN)


def test_decisions_are_recorded(onto):
    onto.objects("Member").secure(AI).all()
    with pytest.raises(PolicyError):
        onto.objects("Member").secure(AI).where({"field": "phone", "op": "not_null"}).all()
    onto.objects("Member").secure(LIBRARIAN).all()                    # 사람의 조회는 기록 대상이 아니다
    rows = engine_rows(onto, "policy_decisions")
    kinds = sorted((r["decision"], r["kind"]) for r in rows)
    assert kinds == [("allow", "read"), ("deny", "property")]
    read = next(r for r in rows if r["kind"] == "read")
    assert read["actor"]["id"] == "agent-01" and read["object_type"] == "Member"
    assert read["detail"]["rows"] == 4 and read["detail"]["hidden"] == ["phone"]


def test_function_inputs_respect_row_policy(onto):
    f = onto.functions
    assert f.call_as(MEMBER, "member_summary", member="M001") == {"open": 1, "overdue": 0, "remaining": 1}
    with pytest.raises(PolicyError, match="own_records"):
        f.call_as(MEMBER, "member_summary", member="M002")
    assert [o.pk for o in f.call_as(MEMBER, "open_loans", member="M001")] == ["L000002"]


def test_actor_view(onto):
    view = onto.policy.describe_for(MEMBER)
    assert view and onto.policy.describe_for(LIBRARIAN) is not None


def test_jwt_round_trip(db_url):
    pytest.importorskip("jwt")
    from minionto.auth import AuthError, JwtAuth
    auth = JwtAuth()
    token = auth.issue(sub="agent-01", role="AI비서", actor_type="agent", scopes=["objects:read"])
    who = auth.authenticate(token)
    assert who.actor["id"] == "agent-01" and who.actor["role"] == "AI비서" and who.actor["type"] == "agent"
    assert who.has("objects:read") and not who.has("actions:apply") and who.method == "jwt" and who.token_id
    old = auth.issue(sub="a", role="사서", actor_type="human", scopes=[],
                     now=datetime.now(timezone.utc) - timedelta(hours=3))
    for bad in (old, token[:-2] + "xx", "not-a-token"):
        with pytest.raises(AuthError):
            auth.authenticate(bad)
    with pytest.raises(AuthError):
        auth.issue(sub="a", role="사서", actor_type="robot", scopes=[])
    with pytest.raises(AuthError):
        auth.issue(sub="a", role="사서", actor_type="human", scopes=["everything"])
