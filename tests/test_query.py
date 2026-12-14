"""조회: Object Engine · Link Engine · Function Engine"""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal

import pytest

from minionto import QueryError
from minionto.functions import FunctionError


def ids(objset) -> list:
    return [o.pk for o in objset]


# ================================================================ 조건
def test_equality_and_lists(onto):
    books = onto.objects("Book")
    assert ids(books.where(status="대출가능").order_by("book_id")) == ["B002", "B003", "B004"]
    assert ids(books.where(status=["대출중", "정리중"]).order_by("book_id")) == ["B001", "B005", "B006", "B008"]
    assert books.where({"field": "status", "op": "not_in", "value": ["폐기", "정리중"]}).count() == 5
    assert books.where({"field": "status", "op": "in", "value": []}).count() == 0


def test_null_safe_comparisons(onto):
    books = onto.objects("Book")
    assert ids(books.where({"field": "needs_repair", "op": "is_null"}).order_by("book_id")) == ["B001", "B003"]
    assert books.where({"field": "needs_repair", "op": "not_null"}).count() == 6
    # ne 는 NULL 도 '다르다'로 본다: true 가 아닌 것 = false 4권 + NULL 2권
    assert books.where({"field": "needs_repair", "op": "ne", "value": True}).count() == 6
    assert books.where({"not": {"field": "needs_repair", "op": "eq", "value": True}}).count() == 6


def test_logic_and_ranges(onto):
    books = onto.objects("Book")
    cond = {"any": [{"field": "price", "op": "gte", "value": 100000},
                    {"all": [{"field": "category", "op": "eq", "value": "과학"},
                             {"field": "price", "op": "lt", "value": 20000}]}]}
    assert ids(books.where(cond).order_by("book_id")) == ["B004", "B005"]
    loans = onto.objects("Loan")
    assert ids(loans.where({"field": "loaned_at", "op": "gte", "value": "2027-01-01"}).order_by("loan_id")) == \
        ["L000001", "L000002", "L000005"]


def test_today_reference(onto):
    overdue = onto.objects("Loan").where({"field": "returned_at", "op": "is_null"}).where(
        {"field": "due_date", "op": "lt", "value": "$today"})
    assert ids(overdue) == ["L000001"]


# ================================================================ 링크
def test_single_valued_path_becomes_left_join(onto):
    q = onto.objects("Loan").where({"field": "book.category", "op": "eq", "value": "기술"}).order_by("loan_id")
    assert ids(q) == ["L000001", "L000003"]
    assert q.sql().count("LEFT JOIN") == 1
    both = q.where({"field": "book.status", "op": "eq", "value": "대출중"}).order_by("book.title")
    assert both.sql().count("LEFT JOIN") == 1                      # 같은 경로는 한 번만 조인
    assert ids(both) == ["L000001"]


def test_some_none_become_exists(onto):
    open_loan = {"link": "loans", "where": {"field": "returned_at", "op": "is_null"}}
    borrowing = onto.objects("Member").where({"some": open_loan}).order_by("member_id")
    assert ids(borrowing) == ["M001", "M002"]
    assert "EXISTS" in borrowing.sql() and "JOIN" not in borrowing.sql()
    assert ids(onto.objects("Member").where({"none": open_loan}).order_by("member_id")) == ["M003", "M004"]
    assert ids(onto.objects("Book").where({"none": {"link": "loans"}}).order_by("book_id")) == ["B003", "B004", "B007"]


def test_many_to_many_uses_through_table(onto):
    data = onto.objects("Book").where({"some": {"link": "tags", "where": {"field": "name", "op": "eq", "value": "데이터"}}})
    assert ids(data.order_by("book_id")) == ["B001", "B002"]
    assert '"book_tags"' in data.sql()
    assert ids(onto.objects("Tag").where(name="입문").pivot("books").order_by("book_id")) == ["B001", "B006"]
    assert ids(onto.get("Book", "B001").tags.order_by("tag_id")) == ["T01", "T04"]


def test_pivot_chain(onto):
    books = onto.objects("Member").where(member_id="M001").pivot("loans").pivot("book").order_by("book_id")
    assert ids(books) == ["B002", "B005"]
    members = onto.objects("Book").where(category="인문").pivot("loans").pivot("member")
    assert ids(members) == ["M003"]


def test_object_navigation(onto):
    loan = onto.get("Loan", "L000002")
    assert (loan.member.name, loan.book.title) == ("김하늘", "별의 일생")
    assert ids(loan.member.loans.order_by("loan_id")) == ["L000002", "L000003"]
    assert onto.get("Loan", "L999999") is None
    assert onto.objects("Book").where(book_id="B001").one().pk == "B001"
    assert onto.objects("Book").where(book_id="none").first() is None
    assert not onto.objects("Book").where(book_id="none").exists()


# ================================================================ 정렬·집계·페이지
def test_enum_order_follows_definition(onto):
    members = onto.objects("Member")
    assert ids(members.order_by("grade", "member_id")) == ["M002", "M004", "M001", "M003"]     # 일반 < 우수 < 명예
    assert ids(members.order_by("-grade", "member_id")) == ["M003", "M001", "M002", "M004"]
    assert ids(onto.objects("Loan").order_by("-member.grade", "loan_id").limit(2)) == ["L000004", "L000002"]


def test_limit_offset(onto):
    q = onto.objects("Book").order_by("-price")
    assert ids(q.limit(2)) == ["B004", "B002"]
    assert ids(q.limit(2).offset(2)) == ["B003", "B001"]
    assert q.count() == 8


def test_rows_count_by_aggregate(onto):
    rows = onto.objects("Loan").where({"field": "returned_at", "op": "is_null"}).order_by("loan_id").rows(
        "loan_id", "member.name", "book.title")
    assert rows == [{"loan_id": "L000001", "member.name": "이바다", "book.title": "온톨로지 입문"},
                    {"loan_id": "L000002", "member.name": "김하늘", "book.title": "별의 일생"}]
    assert onto.objects("Book").count_by("category") == [
        {"category": "기술", "count": 3}, {"category": "인문", "count": 3}, {"category": "과학", "count": 2}]
    by_member = {r["member.name"]: r["count"] for r in onto.objects("Loan").count_by("member.name")}
    assert by_member == {"김하늘": 2, "이바다": 1, "박나무": 1, "최구름": 1}
    agg = onto.objects("Book").where(category="과학").aggregate(total=("sum", "price"), top=("max", "price"), n="count")
    assert agg == {"total": Decimal("40500.50"), "top": Decimal("21000.00"), "n": 2}


def test_value_types(onto):
    book, loan, member = onto.get("Book", "B005"), onto.get("Loan", "L000001"), onto.get("Member", "M003")
    assert book.price == Decimal("19500.50") and isinstance(book.price, Decimal)
    assert book.rare is False and onto.get("Book", "B004").rare is True and onto.get("Book", "B001").needs_repair is None
    assert loan.loaned_at == date(2027, 1, 5) and loan.returned_at is None
    assert loan.created_at == datetime(2027, 1, 5, 10, 0, 0)
    assert member.phone is None and member.max_loans == 5
    assert book.to_dict()["price"] == Decimal("19500.50")


# ================================================================ 오류
def test_to_many_path_cannot_be_compared(onto):
    with pytest.raises(QueryError):
        onto.objects("Member").where({"field": "loans.due_date", "op": "lt", "value": "2027-01-01"}).all()
    with pytest.raises(QueryError):
        onto.objects("Member").order_by("loans.due_date").all()


def test_invalid_names_and_values(onto):
    with pytest.raises(QueryError):
        onto.objects("Magazine")
    with pytest.raises(QueryError):
        onto.objects("Book").where(colour="red").all()
    with pytest.raises(QueryError):
        onto.objects("Book").where(status="분실").all()                  # enum 에 없는 값
    with pytest.raises(QueryError):
        onto.objects("Loan").where({"field": "reader.name", "op": "eq", "value": "x"}).all()
    with pytest.raises(QueryError):
        onto.objects("Book").where({"function": "can_borrow", "args": {"member": "M001"}}).all()


def test_values_are_quoted_not_injected(onto):
    evil = "x' OR '1'='1"
    q = onto.objects("Book").where(title=evil)
    assert q.count() == 0
    assert "x'' OR ''1''=''1" in q.sql()
    assert onto.objects("Book").count() == 8


def test_params_binding(onto):
    q = onto.objects("Loan").where({"field": "member_id", "op": "eq", "value": "$params.who"})
    assert ids(q.bind(who="M001").order_by("loan_id")) == ["L000002", "L000003"]
    mine = onto.objects("Loan").where({"field": "member_id", "op": "eq", "value": "$actor.id"})
    assert mine.as_actor({"id": "M003", "role": "회원", "type": "human"}).count() == 1


# ================================================================ Function
def test_functions(onto):
    f = onto.functions
    assert f.call("can_borrow", member="M001") is True            # 한도 2, 대출 중 1
    assert f.call("can_borrow", member="M002") is False           # 한도 1, 대출 중 1
    assert f.call("can_borrow", member=onto.get("Member", "M003")) is True
    assert f.call("member_summary", member="M002") == {"open": 1, "overdue": 1, "remaining": 0}
    assert f.call("member_summary", member="M001") == {"open": 1, "overdue": 0, "remaining": 1}
    assert ids(f.call("open_loans", member="M001")) == ["L000002"]


def test_function_input_errors(onto):
    f = onto.functions
    for bad in ({}, {"member": "M999"}, {"member": "M001", "extra": 1}):
        with pytest.raises(FunctionError):
            f.call("can_borrow", **bad)
    with pytest.raises(FunctionError):
        f.call("no_such_function")


def test_function_output_contract_is_checked(connect, tmp_path):
    """boolean 을 돌려준다고 선언하고 None 을 돌려주는 구현은 엔진이 잡는다"""
    import shutil

    from conftest import LIBRARY
    shutil.copy(LIBRARY, tmp_path / "ontology.yaml")
    (tmp_path / "functions.py").write_text(
        "def can_borrow(ctx, member):\n    return None\n"
        "def member_summary(ctx, member):\n    return {'open': 1}\n"
        "def open_loans(ctx, member):\n    return []\n", encoding="utf-8")
    client = connect(tmp_path / "ontology.yaml")
    with pytest.raises(FunctionError):
        client.functions.call("can_borrow", member="M001")
    with pytest.raises(FunctionError):
        client.functions.call("member_summary", member="M001")
    assert client.functions.call("open_loans", member="M001") == []
