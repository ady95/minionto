"""SQL 조립기 — 문자열 이어 붙이기 대신 조각(식별자·값·SQL 문)을 조립한다

    q = SQL("SELECT {} FROM {} WHERE {} = {}").format(
        SQL(", ").join(Identifier(c) for c in cols), Identifier("books"), Identifier("t0", "status"), Literal("대출중"))

    q.as_string()                # 값을 인용해 넣은 문자열 (보여 주기용 · PostgreSQL 실행용)
    q.render(dialect, params)    # (자리표시자를 쓴 문자열, 값 목록) — 값을 따로 넘기는 드라이버용

psycopg.sql 과 같은 모양이지만 드라이버에 의존하지 않고, 인용 규칙은 방언(Dialect)이 정한다.
PostgreSQL 방언의 출력은 psycopg 의 출력과 글자 단위로 같다 (tests/test_sqlbuild.py 가 비교한다).
"""

from __future__ import annotations

import re
import string
import uuid
from collections.abc import Iterable, Iterator, Sequence
from datetime import date, datetime, time, timezone
from decimal import Decimal
from typing import Any


# ====================================================================== 방언
class Dialect:
    """값과 이름을 SQL 문자열로 바꾸는 규칙"""
    name = ""
    placeholder = "%s"

    def identifier(self, *names: str) -> str:
        return ".".join('"' + n.replace('"', '""') + '"' for n in names)

    def literal(self, value: Any) -> str:
        raise NotImplementedError

    # ---- DB 마다 표기가 다른 식 (조각을 받아 조각을 돌려준다)
    def distinct_from(self, left: Composable, right: Composable) -> Composable:
        """NULL 도 값으로 치는 '다르다'"""
        raise NotImplementedError

    def enum_order(self, column: Composable, values: Sequence[Any]) -> Composable:
        """enum 을 정의한 값 순서로 정렬하기 위한 식 (값의 위치)"""
        raise NotImplementedError

    def cast_text(self, expr: Composable) -> Composable:
        raise NotImplementedError

    def limit_offset(self, limit: int | None, offset: int) -> list[Composable]:
        parts: list[Composable] = []
        if limit is not None:
            parts.append(SQL("LIMIT {}").format(Literal(limit)))
        if offset:
            parts.append(SQL("OFFSET {}").format(Literal(offset)))
        return parts


class PostgresDialect(Dialect):
    name = "postgres"

    def distinct_from(self, left: Composable, right: Composable) -> Composable:
        return SQL("{} IS DISTINCT FROM {}").format(left, right)

    def enum_order(self, column: Composable, values: Sequence[Any]) -> Composable:
        return SQL("array_position(ARRAY[{}]::text[], {}::text)").format(
            SQL(", ").join(Literal(v) for v in values), column)

    def cast_text(self, expr: Composable) -> Composable:
        return SQL("{}::text").format(expr)

    @staticmethod
    def _text(value: str) -> str:
        if "\x00" in value:
            raise ValueError("문자열에 NUL 문자가 있습니다")
        out = value.replace("'", "''")
        if "\\" in out:                                  # 백슬래시가 있으면 이스케이프 문자열로 (앞의 공백 포함)
            return " E'" + out.replace("\\", "\\\\") + "'"
        return "'" + out + "'"

    @staticmethod
    def _signed(text: str) -> str:
        return " " + text if text.startswith("-") else text      # 음수 앞 공백: 'x - -1' 이 주석(--)이 되지 않게

    def literal(self, value: Any) -> str:
        if value is None:
            return "NULL"
        if isinstance(value, bool):
            return "true" if value else "false"
        if isinstance(value, int):
            return self._signed(str(value))
        if isinstance(value, float):
            if value != value:
                return "'NaN'::float8"
            if value in (float("inf"), float("-inf")):
                return "'Infinity'::float8" if value > 0 else "'-Infinity'::float8"
            return self._signed(str(value))
        if isinstance(value, Decimal):
            if value.is_nan():
                return "'NaN'::numeric"
            if value.is_infinite():
                return "'Infinity'::numeric" if value > 0 else "'-Infinity'::numeric"
            return self._signed(str(value))
        if isinstance(value, str):
            return self._text(value)
        if isinstance(value, datetime):
            return f"'{value}'::" + ("timestamptz" if value.tzinfo is not None else "timestamp")
        if isinstance(value, date):
            return f"'{value}'::date"
        if isinstance(value, time):
            return f"'{value}'::" + ("timetz" if value.tzinfo is not None else "time")
        if isinstance(value, uuid.UUID):
            return f"'{value.hex}'::uuid"
        try:                                             # 그 밖의 타입(bytes · list …)은 드라이버의 규칙에 맡긴다
            from psycopg import sql as _pg
        except ImportError:
            raise TypeError(f"SQL 값으로 쓸 수 없는 타입입니다: {type(value).__name__}") from None
        return _pg.Literal(value).as_string()


class SqliteDialect(Dialect):
    """SQLite 에는 날짜·시각·boolean·decimal 타입이 없다 — 날짜·시각은 ISO 문자열, boolean 은 1/0 으로 쓴다"""
    name = "sqlite"
    placeholder = "?"

    def literal(self, value: Any) -> str:
        value = self.adapt(value)
        if value is None:
            return "NULL"
        if isinstance(value, (int, float)):
            return repr(value)
        if isinstance(value, bytes):
            return "X'" + value.hex() + "'"
        if isinstance(value, str):
            if "\x00" in value:
                raise ValueError("문자열에 NUL 문자가 있습니다")
            return "'" + value.replace("'", "''") + "'"
        raise TypeError(f"SQL 값으로 쓸 수 없는 타입입니다: {type(value).__name__}")

    @staticmethod
    def adapt(value: Any) -> Any:
        """Python 값 → SQLite 에 저장하는 값 (실행할 때 파라미터에도 같은 규칙을 쓴다)"""
        if value is None or isinstance(value, (str, bytes)):
            return value
        if isinstance(value, bool):
            return int(value)
        if isinstance(value, int):
            return value
        if isinstance(value, float):
            return None if value != value else value
        if isinstance(value, Decimal):
            if not value.is_finite():
                return None
            return int(value) if value == value.to_integral_value() and value.as_tuple().exponent >= 0 else float(value)
        if isinstance(value, datetime):
            if value.tzinfo is not None:                 # 시간대가 있으면 UTC 로 맞춰 한 가지 형식으로 저장한다
                value = value.astimezone(timezone.utc).replace(tzinfo=None)
            return value.isoformat(sep=" ")
        if isinstance(value, (date, time)):
            return value.isoformat()
        if isinstance(value, uuid.UUID):
            return str(value)
        raise TypeError(f"SQL 값으로 쓸 수 없는 타입입니다: {type(value).__name__}")

    def distinct_from(self, left: Composable, right: Composable) -> Composable:
        return SQL("{} IS NOT {}").format(left, right)

    def enum_order(self, column: Composable, values: Sequence[Any]) -> Composable:
        whens = SQL(" ").join(SQL("WHEN {} THEN {}").format(Literal(v), Literal(i)) for i, v in enumerate(values, 1))
        return SQL("CASE {} {} END").format(column, whens)

    def cast_text(self, expr: Composable) -> Composable:
        return SQL("CAST({} AS TEXT)").format(expr)

    def limit_offset(self, limit: int | None, offset: int) -> list[Composable]:
        if limit is None and offset:                     # SQLite 는 LIMIT 없이 OFFSET 만 쓸 수 없다
            limit = -1
        return super().limit_offset(limit, offset)


POSTGRES = PostgresDialect()
SQLITE = SqliteDialect()


def _dialect(context: Any) -> Dialect:
    """Dialect · Backend(sql_dialect 를 가진 것) · None → Dialect. 그 밖(드라이버 연결 등)은 PostgreSQL 로 본다"""
    if isinstance(context, Dialect):
        return context
    return getattr(context, "sql_dialect", None) or POSTGRES


# ====================================================================== 조각
class Composable:
    def __init__(self, obj: Any):
        self._obj = obj

    def __repr__(self) -> str:
        return f"{type(self).__name__}({self._obj!r})"

    def __eq__(self, other: object) -> bool:
        return type(self) is type(other) and self._obj == other._obj     # type: ignore[attr-defined]

    def __hash__(self) -> int:
        return hash((type(self).__name__, repr(self._obj)))

    def __add__(self, other: Composable) -> Composed:
        if isinstance(other, Composed):
            return Composed([self]) + other
        if isinstance(other, Composable):
            return Composed([self, other])
        return NotImplemented

    def __mul__(self, n: int) -> Composed:
        return Composed([self] * n)

    def _parts(self) -> Iterator[Composable]:
        yield self

    def _text(self, dialect: Dialect) -> str:
        raise NotImplementedError

    def as_string(self, context: Any = None) -> str:
        """값을 인용해 넣은 SQL 문자열. context: Backend 또는 Dialect (생략하면 PostgreSQL)"""
        d = _dialect(context)
        return "".join(p._text(d) for p in self._parts())

    def render(self, context: Any = None, params: Sequence[Any] | None = None) -> tuple[str, list[Any]]:
        """값을 자리표시자로 바꾼 SQL 과 값 목록. params 는 SQL 에 이미 있는 자리표시자(%s)의 값이다.
        조립한 값(Literal)과 params 를 SQL 에 나오는 순서대로 한 목록으로 합친다."""
        d = _dialect(context)
        given, out, values = list(params or ()), [], []
        used = 0
        for p in self._parts():
            if isinstance(p, Literal):
                out.append(d.placeholder)
                values.append(p._obj)
                continue
            if isinstance(p, Placeholder):
                n, text = 1, d.placeholder
            elif isinstance(p, SQL):
                n = len(_PLACEHOLDER.findall(p._obj.replace("%%", "")))
                text = p._obj if d.placeholder == "%s" else _PLACEHOLDER_OR_ESCAPE.sub(
                    lambda m: "%" if m.group(0) == "%%" else d.placeholder, p._obj)
            else:
                n, text = 0, p._text(d)
            if used + n > len(given):
                raise ValueError(f"자리표시자가 값보다 많습니다 (값 {len(given)}개)")
            values += given[used:used + n]
            used += n
            out.append(text)
        if used != len(given):
            raise ValueError(f"값이 자리표시자보다 많습니다 (자리표시자 {used}개, 값 {len(given)}개)")
        return "".join(out), values


_PLACEHOLDER = re.compile(r"%s")
_PLACEHOLDER_OR_ESCAPE = re.compile(r"%%|%s")
_formatter = string.Formatter()


class SQL(Composable):
    """SQL 문 조각. 바깥에서 온 값은 넣지 않는다 — 값은 Literal, 이름은 Identifier 로"""

    def __init__(self, obj: str):
        if not isinstance(obj, str):
            raise TypeError(f"SQL 은 문자열로 만듭니다: {obj!r}")
        super().__init__(obj)

    def _text(self, dialect: Dialect) -> str:
        return self._obj

    def format(self, *args: Any, **kwargs: Any) -> Composed:
        rv: list[Composable] = []
        autonum: int | None = 0
        for pre, name, spec, conv in _formatter.parse(self._obj):
            if spec:
                raise ValueError("형식 지정({:…})은 쓸 수 없습니다")
            if conv:
                raise ValueError("변환 지정({!…})은 쓸 수 없습니다")
            if pre:
                rv.append(SQL(pre))
            if name is None:
                continue
            if name.isdigit():
                if autonum:
                    raise ValueError("자동 번호({})와 직접 번호({0})를 섞을 수 없습니다")
                rv.append(args[int(name)])
                autonum = None
            elif not name:
                if autonum is None:
                    raise ValueError("자동 번호({})와 직접 번호({0})를 섞을 수 없습니다")
                rv.append(args[autonum])
                autonum += 1
            else:
                rv.append(kwargs[name])
        return Composed(rv)

    def join(self, seq: Iterable[Any]) -> Composed:
        rv: list[Any] = []
        for i, item in enumerate(seq):
            if i:
                rv.append(self)
            rv.append(item)
        return Composed(rv)


class Identifier(Composable):
    """테이블·컬럼 이름. Identifier("t0", "status") → "t0"."status" """

    def __init__(self, *names: str):
        if not names:
            raise TypeError("Identifier 에는 이름이 하나 이상 필요합니다")
        for n in names:
            if not isinstance(n, str):
                raise TypeError(f"Identifier 의 이름은 문자열입니다: {n!r}")
        super().__init__(names)

    def _text(self, dialect: Dialect) -> str:
        return dialect.identifier(*self._obj)


class Literal(Composable):
    """SQL 에 넣을 값"""

    def _text(self, dialect: Dialect) -> str:
        return dialect.literal(self._obj)


class Placeholder(Composable):
    """실행할 때 값을 넘길 자리"""

    def __init__(self) -> None:
        super().__init__("")

    def _text(self, dialect: Dialect) -> str:
        return dialect.placeholder


class Composed(Composable):
    """조각의 나열. 조각이 아닌 것은 값(Literal)으로 본다"""

    def __init__(self, seq: Iterable[Any]):
        super().__init__([x if isinstance(x, Composable) else Literal(x) for x in seq])

    def __add__(self, other: Composable) -> Composed:
        if isinstance(other, Composed):
            return Composed(self._obj + other._obj)
        if isinstance(other, Composable):
            return Composed([*self._obj, other])
        return NotImplemented

    def __iter__(self) -> Iterator[Composable]:
        return iter(self._obj)

    def _parts(self) -> Iterator[Composable]:
        for x in self._obj:
            yield from x._parts()

    def join(self, joiner: SQL | str) -> Composed:
        if isinstance(joiner, str):
            joiner = SQL(joiner)
        return joiner.join(self._obj)


__all__ = ["POSTGRES", "SQL", "SQLITE", "Composable", "Composed", "Dialect", "Identifier", "Literal", "Placeholder",
           "PostgresDialect", "SqliteDialect"]
