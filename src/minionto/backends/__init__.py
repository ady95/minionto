"""DB 백엔드 — 접속 URL 의 스킴으로 구현을 고른다

    postgresql://…  ·  postgresql+psycopg://…             → PostgreSQL (psycopg 필요: minionto[postgres])
    sqlite:///상대/경로.db  ·  sqlite:////절대/경로.db                 → SQLite (표준 라이브러리)
"""

from __future__ import annotations

from typing import Any

from .base import Backend


class BackendError(Exception):
    pass


_POSTGRES = ("postgresql", "postgres", "postgresql+psycopg")


def _scheme(url: str) -> str:
    scheme = url.split("://", 1)[0].lower() if "://" in url else ""
    if scheme in _POSTGRES or scheme == "sqlite":
        return scheme
    raise BackendError(f"지원하지 않는 DB 접속 URL 입니다: {scheme or url[:20]}:// (지원: postgresql://, sqlite:///)")


def connect(url: str, **kw: Any) -> Backend:
    if _scheme(url) == "sqlite":
        from .sqlite import SqliteBackend
        return SqliteBackend.connect(url, **kw)
    return _postgres().connect(url, **kw)


def dialect_for(url: str):
    """접속 URL 이 가리키는 DB 의 SQL 표기 규칙 (연결하지 않는다)"""
    from ..sqlbuild import POSTGRES, SQLITE
    return SQLITE if _scheme(url) == "sqlite" else POSTGRES


def wrap(conn: Any) -> Backend:
    """이미 열어 둔 드라이버 연결을 Backend 로 감싼다"""
    if isinstance(conn, Backend):
        return conn
    import sqlite3
    if isinstance(conn, sqlite3.Connection):
        from .sqlite import SqliteBackend
        return SqliteBackend(conn)
    return _postgres()(conn)


def _postgres():
    try:
        from .postgres import PostgresBackend
    except ImportError as e:
        if (e.name or "").split(".")[0] != "psycopg":
            raise
        raise BackendError("PostgreSQL 에 연결하려면 psycopg 가 필요합니다: pip install 'minionto[postgres]'") from None
    return PostgresBackend


__all__ = ["Backend", "BackendError", "connect", "dialect_for", "wrap"]
