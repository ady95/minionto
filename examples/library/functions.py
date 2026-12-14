"""도서관 온톨로지 Function 구현

계약(입력·출력 타입)은 ontology.yaml 의 functions 에 있고, 여기에는 계산만 있다.
첫 인자 ctx 는 FunctionContext — 온톨로지 조회(ctx.objects)와 기준일(ctx.today)을 준다.
테이블·컬럼 이름 대신 객체·링크 이름만 쓴다.
"""

from __future__ import annotations

NOT_RETURNED = {"field": "returned_at", "op": "is_null"}


def open_loans(ctx, member):
    """회원이 아직 반납하지 않은 대출 목록"""
    return member.loans.where(NOT_RETURNED).order_by("loaned_at").all()


def can_borrow(ctx, member):
    """반납하지 않은 대출이 최대 대출 권수보다 적은가"""
    return member.loans.where(NOT_RETURNED).count() < member.max_loans


def member_summary(ctx, member):
    """회원의 대출 현황 (대출 중 권수, 연체 권수, 남은 한도)"""
    opened = member.loans.where(NOT_RETURNED)
    overdue = opened.where({"field": "due_date", "op": "lt", "value": "$today"}).count()
    n = opened.count()
    return {"open": n, "overdue": overdue, "remaining": max(member.max_loans - n, 0)}
