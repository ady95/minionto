"""DB 없이 도는 패키지 점검: 예제 정의 검증, JSON Schema, 명령줄 도구, 모듈 불러오기"""

from __future__ import annotations

import importlib
import json
from pathlib import Path

import pytest

import minionto
from minionto import OntologyLoadError, Schema, load, validate
from minionto.cli import main

ROOT = Path(__file__).resolve().parent.parent
LIBRARY = ROOT / "examples" / "library" / "ontology.yaml"

# 모듈 → 필요한 선택 의존성 (없으면 그 모듈만 건너뛴다)
MODULES = {
    "actions": [], "agent": [], "audit": [], "claude": [], "cli": [], "codegen": [], "db": [], "describe": [],
    "functions": [], "loader": [], "metamodel": [], "objects": [], "outbox": [], "policy": [],
    "query": [], "registry": [], "schema": [], "sqlbuild": [], "states": [], "subscriptions": [], "validator": [],
    "auth": ["jwt"], "api": ["fastapi", "jwt"], "sdk": ["httpx"], "llm": ["httpx"],
    "mcp_server": ["mcp", "jwt"], "langgraph": ["langgraph.graph"], "semantic": ["rdflib"], "reasoning": ["rdflib", "owlrl"],
}


def test_every_module_is_listed():
    found = {p.stem for p in (ROOT / "src" / "minionto").glob("*.py")} - {"__init__", "__main__"}
    assert found == set(MODULES)


@pytest.mark.parametrize("name", sorted(MODULES))
def test_module_imports(name):
    for dep in MODULES[name]:
        pytest.importorskip(dep)
    importlib.import_module(f"minionto.{name}")


def test_version():
    assert minionto.__version__


def test_library_example_is_valid():
    onto = load(LIBRARY)
    report = validate(onto)
    assert report.ok, [str(i) for i in report.errors]
    assert set(onto.object_types) == {"Member", "Book", "Loan", "Tag", "Notice"}
    assert set(onto.actions) == {"lend_book", "return_book", "shelve_book", "discard_book", "extend_loan",
                                 "change_loan_limit", "record_notice"}
    assert not report.warnings, [str(i) for i in report.warnings]


def test_link_paths_resolve():
    schema = Schema(load(LIBRARY))
    assert set(schema.links["Loan"]) == {"member", "book"}
    assert schema.links["Loan"]["member"].target == "Member"


def test_typo_is_reported(tmp_path):
    bad = tmp_path / "ontology.yaml"
    bad.write_text(LIBRARY.read_text(encoding="utf-8").replace("cardinality:", "cardinalty:"), encoding="utf-8")
    with pytest.raises(OntologyLoadError):
        load(bad)


def test_unknown_reference_is_reported(tmp_path):
    bad = tmp_path / "ontology.yaml"
    bad.write_text(LIBRARY.read_text(encoding="utf-8").replace("target: Book", "target: Magazine"), encoding="utf-8")
    assert not validate(load(bad)).ok


def test_cli_validate(capsys):
    assert main(["validate", str(LIBRARY)]) == 0
    assert capsys.readouterr().out


def test_json_schema_is_current(capsys):
    """schema/minionto.schema.json 은 메타모델에서 생성한 것과 같아야 한다"""
    assert main(["schema"]) == 0
    generated = json.loads(capsys.readouterr().out)
    saved = json.loads((ROOT / "schema" / "minionto.schema.json").read_text(encoding="utf-8"))
    assert generated == saved


def test_engine_imports_without_a_database_driver():
    """psycopg 는 PostgreSQL 에 연결할 때만 필요하다 — 없어도 정의 검증과 SQL 생성은 된다"""
    import subprocess
    import sys
    code = f"""
import sys
sys.modules["psycopg"] = None                      # import psycopg → ImportError
import minionto
from minionto import OntologyClient, actions, audit, db, outbox, policy, registry, subscriptions
from minionto.backends import BackendError, connect
c = OntologyClient.open({str(LIBRARY)!r}, "postgresql://localhost/none", today="2027-01-18")
assert '"status" = ' in c.objects("Book").where(status="대출가능").sql()
try:
    c.objects("Book").all()
except BackendError as e:
    assert "minionto[postgres]" in str(e), e
else:
    raise AssertionError("psycopg 없이 연결됨")
try:
    connect("mysql://localhost/x")
except BackendError as e:
    assert "mysql" in str(e)
print("ok")
"""
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, encoding="utf-8")
    assert out.returncode == 0 and out.stdout.strip() == "ok", out.stderr
