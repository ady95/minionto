"""SQL 조립기 — 조립 규칙과, PostgreSQL 표기가 psycopg 와 글자 단위로 같은지"""

from __future__ import annotations

import uuid
from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal

import pytest

from minionto.sqlbuild import POSTGRES, SQL, Composed, Dialect, Identifier, Literal, Placeholder

VALUES = [
    None, True, False, 0, 1, -1, 2**40, -(2**70), 1.5, -1.5, 0.0, -0.0, 1e20, 1e-7, float("inf"), float("-inf"),
    float("nan"), Decimal("35000.00"), Decimal("-0.5"), Decimal("0"), Decimal("1E+3"), Decimal("NaN"),
    Decimal("Infinity"), Decimal("-Infinity"), "", "대출가능", "x' OR '1'='1", "back\\slash", "it's a \\ mix", "100%",
    "줄\n바꿈", '"quoted"', date(2027, 1, 18), datetime(2027, 1, 5, 10, 0, 0), datetime(2027, 1, 5, 10, 0, 0, 123456),
    datetime(2027, 1, 5, 10, 0, tzinfo=timezone.utc), datetime(2027, 1, 5, 10, 0, tzinfo=timezone(timedelta(hours=9))),
    time(9, 30), time(9, 30, 15, 250000), uuid.UUID("12345678-1234-5678-1234-567812345678"),
]
NAMES = ["books", "t0", "member.name", 'we"ird', "한글", "Select", "a b"]


def test_composition():
    q = SQL("SELECT {} FROM {} WHERE {} = {} AND {col} IN ({})").format(
        SQL(", ").join([Identifier("t0", "book_id"), Identifier("t0", "title")]), Identifier("books"),
        Identifier("t0", "status"), Literal("대출중"), SQL(", ").join(Literal(v) for v in (1, 2)), col=Identifier("n"))
    assert isinstance(q, Composed)
    assert q.as_string() == ('SELECT "t0"."book_id", "t0"."title" FROM "books" WHERE "t0"."status" = \'대출중\' '
                             'AND "n" IN (1, 2)')
    assert SQL("{0} {1} {0}").format(Identifier("a"), Literal(1)).as_string() == '"a" 1 "a"'
    assert SQL("a {{}} b").format().as_string() == "a {} b"                    # 이스케이프한 중괄호
    assert SQL("{}").format("값").as_string() == "'값'"                        # 조각이 아닌 것은 값으로
    assert SQL(", ").join([]).as_string() == "" and SQL(", ").join([Identifier("a")]).as_string() == '"a"'
    assert (SQL("a ") + Identifier("b") + SQL(" c")).as_string() == 'a "b" c'
    assert SQL(", ").join(Placeholder() * 3).as_string() == "%s, %s, %s"
    assert Composed([Identifier("a"), Identifier("b")]).join(" = ").as_string() == '"a" = "b"'
    assert Identifier("a") == Identifier("a") and Identifier("a") != Identifier("b") and Literal(1) != Identifier("1")
    for bad in ("{:>5}", "{!r}"):
        with pytest.raises(ValueError):
            SQL(bad).format(1)
    with pytest.raises(ValueError):
        SQL("{} {0}").format(1, 2)
    with pytest.raises(TypeError):
        SQL(1)
    with pytest.raises(TypeError):
        Identifier()


def test_render_keeps_values_out_of_the_sql():
    q = SQL("UPDATE {} SET {} = %s WHERE {} = {} AND x LIKE '50%%' AND {} = ANY(%s)").format(
        Identifier("books"), Identifier("status"), Identifier("title"), Literal("it's"), Identifier("book_id"))
    text, values = q.render(POSTGRES, ["대출중", ["B001"]])
    assert text == 'UPDATE "books" SET "status" = %s WHERE "title" = %s AND x LIKE \'50%%\' AND "book_id" = ANY(%s)'
    assert values == ["대출중", "it's", ["B001"]]                               # SQL 에 나오는 순서대로

    class Qmark(Dialect):
        placeholder = "?"
    text, values = (q + SQL(" LIMIT ") + Placeholder()).render(Qmark(), ["대출중", ["B001"], 5])
    assert text.endswith("x LIKE '50%' AND \"book_id\" = ANY(?) LIMIT ?") and text.count("?") == 4
    assert values == ["대출중", "it's", ["B001"], 5]
    for params in ([], ["a"], ["a", "b", "c"]):
        with pytest.raises(ValueError):
            q.render(POSTGRES, params)


def test_postgres_output_matches_psycopg():
    pg = pytest.importorskip("psycopg").sql
    for v in VALUES:
        assert Literal(v).as_string() == pg.Literal(v).as_string(), repr(v)
    for n in NAMES:
        assert Identifier(n).as_string() == pg.Identifier(n).as_string(), n
    assert Identifier("t0", 'a"b').as_string() == pg.Identifier("t0", 'a"b').as_string()
    ours = SQL("{} = {} AND {} < {}").format(Identifier("t0", "x"), Literal(-1), Identifier("d"), Literal(date(2027, 1, 18)))
    theirs = pg.SQL("{} = {} AND {} < {}").format(pg.Identifier("t0", "x"), pg.Literal(-1), pg.Identifier("d"),
                                                  pg.Literal(date(2027, 1, 18)))
    assert ours.as_string() == theirs.as_string()
    assert Literal(b"ab").as_string() == pg.Literal(b"ab").as_string()          # 그 밖의 타입은 드라이버에 맡긴다


def test_postgres_output_matches_psycopg_on_a_connection(onto, backend):
    """연결의 인코딩·이스케이프 설정을 쓰는 경로와도 같고, 실제로 실행하면 같은 값이 돌아온다"""
    if backend != "postgres":
        pytest.skip("PostgreSQL 전용")
    pg = pytest.importorskip("psycopg").sql
    for v in VALUES:
        assert Literal(v).as_string(onto.db) == pg.Literal(v).as_string(onto.conn), repr(v)
        if v is None or v != v:                                              # NULL · NaN 은 값 비교를 하지 않는다
            continue
        got = onto.db.execute(SQL("SELECT {} AS v").format(Literal(v))).fetchone()["v"]
        assert (float(got) if isinstance(v, float) else got) == v, repr(v)      # 소수 표기는 numeric 으로 읽힌다
    for n in NAMES:
        assert Identifier(n).as_string(onto.db) == pg.Identifier(n).as_string(onto.conn), n
        assert onto.db.execute(SQL("SELECT 1 AS {}").format(Identifier(n))).fetchone() == {n: 1}
