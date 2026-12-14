"""Registry: 정의 버전 등록 · 변경 비교 · 활성화 · 롤백"""

from __future__ import annotations

import pytest
import yaml
from conftest import AI, LIBRARIAN, LIBRARIAN2, LIBRARY, TODAY

from minionto.registry import Package, Registry, RegistryError, diff, suggest_version

FUNCTIONS = {"functions": (LIBRARY.parent / "functions.py").read_text(encoding="utf-8")}


def package(mutate=None, version: str | None = None, functions: dict | None = None) -> Package:
    raw = yaml.safe_load(LIBRARY.read_text(encoding="utf-8"))
    if version:
        raw["ontology"]["version"] = version
    if mutate:
        mutate(raw)
    return Package.from_text(yaml.safe_dump(raw, allow_unicode=True, sort_keys=False), functions or FUNCTIONS)


def levels(old: Package, new: Package) -> list[tuple[str, str]]:
    return sorted((c.level, c.path) for c in diff(old.onto, new.onto))


@pytest.fixture
def reg(db_url):
    r = Registry(db_url)
    yield r
    r.close()


# ================================================================ 변경 비교 (DB 불필요)
def test_package_checksum_covers_definition_and_code():
    base = Package.from_file(LIBRARY)
    assert list(base.function_sources) == ["functions"] and len(base.checksum) == 64
    assert Package.from_file(LIBRARY).checksum == base.checksum
    assert package(version="0.2.1").checksum != package().checksum
    assert package(functions={"functions": FUNCTIONS["functions"] + "\n# 수정\n"}).checksum != package().checksum


def test_diff_levels():
    base = package()
    assert diff(base.onto, base.onto) == []

    def add_optional(raw):
        raw["actions"]["return_book"]["parameters"]["note"] = {"type": "string", "required": False}
        raw["object_types"]["Tag"]["properties"]["color"] = {"type": "string"}
    assert {lv for lv, _ in levels(base, package(add_optional))} == {"compatible"}

    def break_it(raw):
        raw["actions"]["return_book"]["parameters"]["desk"] = {"type": "string"}          # 필수 입력 추가
        del raw["actions"]["discard_book"]["parameters"]["reason"]
        del raw["object_types"]["Tag"]["properties"]["name"]
    broken = levels(base, package(break_it))
    assert ("breaking", "actions.return_book.parameters.desk") in broken
    assert ("breaking", "actions.discard_book.parameters.reason") in broken
    assert sum(lv == "breaking" for lv, _ in broken) >= 3

    def rule(raw):
        raw["object_types"]["Book"]["state_machine"]["transitions"]["discard_book"]["from"] = ["정리중"]
        raw["actions"]["lend_book"]["permission"]["roles"] = ["사서"]
    changed = levels(base, package(rule))
    assert changed and {lv for lv, _ in changed} == {"policy"}
    assert ("policy", "object_types.Book.state_machine.transitions.discard_book") in changed


def test_suggest_version():
    base = package()
    def opt(raw):
        raw["object_types"]["Tag"]["properties"]["color"] = {"type": "string"}
    def brk(raw):
        del raw["object_types"]["Tag"]["properties"]["name"]
    assert suggest_version("0.2.0", []) == "0.2.1"
    assert suggest_version("0.2.0", diff(base.onto, package(opt).onto)) == "0.3.0"
    assert suggest_version("0.2.0", diff(base.onto, package(brk).onto)) == "1.0.0"
    assert suggest_version("latest", []) == "latest"


def test_invalid_definition_is_not_packaged(tmp_path):
    def syntax(raw):
        del raw["actions"]["lend_book"]["display_name"]
    with pytest.raises(RegistryError, match="정의 문법 오류") as e:
        package(syntax)
    assert e.value.details == ["actions.lend_book.display_name: Field required"]
    # 파일에서 만들 때는 참조 검사까지 통과해야 한다
    bad = tmp_path / "ontology.yaml"
    bad.write_text(LIBRARY.read_text(encoding="utf-8").replace("target: Loan", "target: Magazine"), encoding="utf-8")
    with pytest.raises(RegistryError, match="검증 실패"):
        Package.from_file(bad)


# ================================================================ 등록 · 활성화
def test_register_and_activate(reg):
    res = reg.register(LIBRARY, actor=LIBRARIAN, notes="첫 등록")
    assert (res.created, res.base, res.version.status, res.version.version) == (True, None, "draft", "0.2.0")
    assert reg.register(LIBRARY, actor=LIBRARIAN).created is False           # 같은 내용은 다시 만들지 않는다
    with pytest.raises(RegistryError, match="활성 버전이 없습니다"):
        reg.get("library")
    with pytest.raises(RegistryError, match="사람만"):
        reg.activate("library", "0.2.0", actor=AI)
    with pytest.raises(RegistryError, match="직무 분리"):
        reg.activate("library", "0.2.0", actor=LIBRARIAN)
    assert reg.activate("library", "0.2.0", actor=LIBRARIAN2) == []
    active = reg.get("library")
    assert (active.status, active.activated_by["id"], active.notes) == ("active", "U002", "첫 등록")
    assert list(reg.active()) == ["library"]
    with pytest.raises(RegistryError, match="이미 활성"):
        reg.activate("library", "0.2.0", actor=LIBRARIAN2)
    with pytest.raises(RegistryError):
        reg.get("library", "9.9.9")


def test_registered_version_is_immutable(reg):
    reg.register(package(), actor=LIBRARIAN)
    def opt(raw):
        raw["object_types"]["Tag"]["properties"]["color"] = {"type": "string"}
    with pytest.raises(RegistryError, match="이미 다른 내용"):
        reg.register(package(opt), actor=LIBRARIAN)
    with pytest.raises(RegistryError):
        reg.register(package(), actor={})


def test_new_version_is_compared_with_active(reg):
    reg.register(package(), actor=LIBRARIAN)
    reg.activate("library", "0.2.0", actor=LIBRARIAN2)

    def rule(raw):
        raw["actions"]["lend_book"]["permission"]["roles"] = ["사서"]
    res = reg.register(package(rule, "0.3.0"), actor=LIBRARIAN)
    assert res.base == "0.2.0" and res.suggested_version == "0.3.0" and [c.level for c in res.changes] == ["policy"]
    code_only = reg.register(package(version="0.2.1", functions={"functions": FUNCTIONS["functions"] + "\n# 수정\n"}),
                             actor=LIBRARIAN)
    assert [str(c) for c in code_only.changes] == ["[policy] functions: Function 구현 코드 변경"]
    assert [c.level for c in reg.diff("library", "0.2.0", "0.3.0")] == ["policy"]
    assert [(h["version"], h["status"]) for h in reg.history("library")] == \
        [("0.2.0", "active"), ("0.3.0", "draft"), ("0.2.1", "draft")]


def test_breaking_change_needs_explicit_consent_and_rollback(reg, db_url):
    reg.register(package(), actor=LIBRARIAN)
    reg.activate("library", "0.2.0", actor=LIBRARIAN2)

    def brk(raw):
        del raw["actions"]["discard_book"]["parameters"]["reason"]
    reg.register(package(brk, "1.0.0"), actor=LIBRARIAN)
    with pytest.raises(RegistryError) as e:
        reg.activate("library", "1.0.0", actor=LIBRARIAN2)
    assert "allow_breaking" in str(e.value) and e.value.details
    changes = reg.activate("library", "1.0.0", actor=LIBRARIAN2, allow_breaking=True, db_url=db_url)
    assert [c.level for c in changes] == ["breaking"]
    assert [(h["version"], h["status"]) for h in reg.history("library")] == [("0.2.0", "retired"), ("1.0.0", "active")]
    reg.activate("library", "0.2.0", actor=LIBRARIAN, allow_breaking=True)   # 롤백: 물러난 버전을 다시 활성화
    assert reg.get("library").version == "0.2.0" and reg.get("library", "1.0.0").status == "retired"


def test_activation_checks_the_real_database(reg, db_url):
    def missing_column(raw):
        raw["object_types"]["Tag"]["properties"]["color"] = {"type": "string"}
    reg.register(package(missing_column, "0.3.0"), actor=LIBRARIAN)
    with pytest.raises(RegistryError, match="DB 대조 검사 실패") as e:
        reg.activate("library", "0.3.0", actor=LIBRARIAN2, db_url=db_url)
    assert any("color" in d for d in e.value.details)
    assert reg.get("library", "0.3.0").status == "draft"


def test_engine_runs_from_registered_version(reg, db_url):
    """등록된 버전은 정의와 Function 코드를 함께 담는다 — 디스크의 파일 없이 엔진을 연다"""
    reg.register(package(), actor=LIBRARIAN)
    reg.activate("library", "0.2.0", actor=LIBRARIAN2)
    client = reg.get("library").client(db_url, today=TODAY)
    try:
        assert client.functions.call("member_summary", member="M002") == {"open": 1, "overdue": 1, "remaining": 0}
        assert client.actions.apply("lend_book", "B002", actor=LIBRARIAN, params={"member": "M001"}).ok
    finally:
        client.close()
