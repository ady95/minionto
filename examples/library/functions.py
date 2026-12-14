"""도서관 온톨로지 Function 구현

계약(입력·출력 타입)은 ontology.yaml 의 functions 에 있고, 여기에는 계산만 있다.
첫 인자 ctx 는 FunctionContext — 온톨로지 조회(ctx.objects)와 기준일(ctx.today)을 준다.
"""

from __future__ import annotations


def can_borrow(ctx, member):
    """반납하지 않은 대출이 최대 대출 권수보다 적은가"""
    open_loans = member.loans.where({"field": "returned_at", "op": "is_null"}).count()
    return open_loans < member.max_loans
