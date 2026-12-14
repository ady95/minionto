"""온톨로지 정의와 실제 DB 스키마 대조

온톨로지는 운영 DB 위에 얹는 '의미 계층'이다. 정의가 가리키는 테이블·컬럼이
실제로 있고 타입이 맞는지 확인해야 엔진이 안전하게 질의할 수 있다.
"""

from __future__ import annotations

import os

from dotenv import find_dotenv, load_dotenv

from . import sqlbuild as sql
from .backends import connect
from .metamodel import Ontology
from .validator import Report

def load_env() -> None:
    """현재 폴더에서 위로 올라가며 처음 만나는 .env 를 읽는다. 이미 설정된 환경변수는 덮어쓰지 않는다."""
    path = find_dotenv(usecwd=True)
    if path:
        load_dotenv(path)


def database_url(onto: Ontology, override: str | None = None) -> str:
    """환경변수(또는 현재 폴더·상위 폴더의 .env)에서 접속 URL을 읽는다. SQLAlchemy 형식도 허용."""
    if override:
        url = override
    else:
        load_env()
        url = os.getenv(onto.datasource.url_env)
        if not url:
            raise RuntimeError(f"환경변수 {onto.datasource.url_env} 가 없습니다 (.env 확인)")
    return url.replace("postgresql+psycopg://", "postgresql://")


def check_database(onto: Ontology, url: str, report: Report | None = None) -> Report:
    report = report or Report()
    with connect(url) as db:
        tables = db.columns()
        pks = db.primary_keys()
        types = {t: db.property_types(t) for cols in tables.values() for t in cols.values()}

    for name, ot in onto.object_types.items():
        p = f"object_types.{name}"
        table = ot.source.table
        if table not in tables:
            report.error(f"{p}.source.table", f"테이블 '{table}' 이 DB에 없습니다")
            continue
        cols = tables[table]
        for pname, prop in ot.properties.items():
            col = prop.column or pname
            if col not in cols:
                report.error(f"{p}.properties.{pname}", f"컬럼 '{table}.{col}' 이 없습니다")
                continue
            allowed = types[cols[col]]
            if allowed is None:
                report.warning(f"{p}.properties.{pname}", f"알 수 없는 DB 타입 '{cols[col]}'")
            elif prop.type not in allowed:
                report.error(f"{p}.properties.{pname}",
                             f"타입 불일치: DSL {prop.type} ↔ DB {cols[col]} ({table}.{col})")
        pk_prop = ot.properties.get(ot.source.primary_key)
        if pk_prop:
            pk_col = pk_prop.column or ot.source.primary_key
            if pk_col not in pks.get(table, set()):
                report.warning(f"{p}.source.primary_key",
                               f"'{table}.{pk_col}' 에 PRIMARY KEY 제약이 없습니다 (유일성을 DB가 보장하지 않음)")
        unmapped = set(cols) - {prop.column or n for n, prop in ot.properties.items()}
        if unmapped:
            report.warning(p, f"온톨로지에 매핑하지 않은 컬럼: {', '.join(sorted(unmapped))}")

    for name, lt in onto.link_types.items():
        if lt.through is None:
            continue
        t = lt.through
        p = f"link_types.{name}.through"
        if t.table not in tables:
            report.error(f"{p}.table", f"테이블 '{t.table}' 이 DB에 없습니다")
            continue
        for col in (t.from_column, t.to_column):
            if col not in tables[t.table]:
                report.error(p, f"컬럼 '{t.table}.{col}' 이 없습니다")
    return report


def count_rows(onto: Ontology, url: str) -> dict[str, int]:
    """객체 타입별 행 수 (describe 명령용)"""
    counts = {}
    with connect(url) as db:
        for name, ot in onto.object_types.items():
            q = sql.SQL("SELECT count(*) AS n FROM {}").format(sql.Identifier(ot.source.table))
            counts[name] = db.execute(q).fetchone()["n"]
    return counts
