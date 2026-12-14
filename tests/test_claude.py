"""Claude Code 연동 설정 만들기 (DB 를 쓰지 않는다)"""

from __future__ import annotations

import io
import json
import shutil

import pytest
from conftest import LIBRARY

from minionto import claude
from minionto.cli import main


@pytest.fixture
def project(tmp_path):
    folder = tmp_path / "examples" / "library"
    folder.mkdir(parents=True)
    for name in ("ontology.yaml", "functions.py"):
        shutil.copy(LIBRARY.parent / name, folder / name)
    return tmp_path, folder / "ontology.yaml"


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def test_init_writes_the_project_files(project):
    root, file = project
    changes = claude.init(file, root=root, confirm="elicit")
    assert {c.status for c in changes} == {"created"} and len(changes) == 5
    server = read(root / ".mcp.json")["mcpServers"]["library"]
    assert server == {"command": "minionto", "env": {"MINIONTO_TOKEN": "${MINIONTO_LIBRARY_TOKEN}"},
                      "args": ["mcp", "examples/library/ontology.yaml", "--task", "new", "--max-calls", "200",
                               "--confirm", "elicit"]}
    assert "TOKEN}" in json.dumps(server) and "eyJ" not in (root / ".mcp.json").read_text(encoding="utf-8")   # 토큰은 쓰지 않는다
    perms = read(root / ".claude" / "settings.json")["permissions"]
    assert "mcp__library__get_object" in perms["allow"] and perms["ask"] == ["mcp__library__run_action"]
    assert "Bash(minionto validate *)" in perms["allow"] and "Bash(python -m minionto run *--commit*)" in perms["deny"]
    assert "Bash(minionto agent confirm *)" in perms["deny"] and "Read(./.env)" in perms["deny"]
    [group] = read(root / ".claude" / "settings.json")["hooks"]["PostToolUse"]
    assert group["matcher"] == "Edit|Write" and group["hooks"][0]["command"] == "minionto claude hook examples/library/ontology.yaml"
    for skill in ("minionto-authoring", "minionto-operations"):
        text = (root / ".claude" / "skills" / skill / "SKILL.md").read_text(encoding="utf-8")
        assert text.startswith(f"---\nname: {skill}\ndescription: ") and len(text.splitlines()) < 500
    agent = (root / ".claude" / "agents" / "library-clerk.md").read_text(encoding="utf-8")
    assert "tools: mcp__library__*\n" in agent and "{{" not in agent and "도서관 대출 온톨로지" in agent


def test_init_keeps_what_is_already_there(project):
    root, file = project
    (root / ".mcp.json").write_text(json.dumps({"mcpServers": {"other": {"command": "x"}}}), encoding="utf-8")
    (root / ".claude").mkdir()
    (root / ".claude" / "settings.json").write_text(json.dumps(
        {"model": "sonnet", "permissions": {"allow": ["Bash(ls *)"], "deny": ["Bash(rm *)"]}}), encoding="utf-8")
    claude.init(file, root=root, style="per_action", command="uv run minionto")
    servers = read(root / ".mcp.json")["mcpServers"]
    assert servers["other"] == {"command": "x"} and servers["library"]["command"] == "uv"
    assert servers["library"]["args"][:4] == ["run", "minionto", "mcp", "examples/library/ontology.yaml"]
    assert servers["library"]["args"][-2:] == ["--style", "per_action"]
    settings = read(root / ".claude" / "settings.json")
    assert settings["model"] == "sonnet" and settings["permissions"]["allow"][0] == "Bash(ls *)"
    assert "Bash(rm *)" in settings["permissions"]["deny"]
    assert "mcp__library__lend_book" in settings["permissions"]["ask"]              # Action 마다 도구 하나 — 실행은 묻는다
    assert "mcp__library__check_action" not in settings["permissions"]["allow"]     # 이 형식에는 없는 도구
    again = claude.init(file, root=root, style="per_action", command="uv run minionto")
    assert {c.status for c in again} == {"unchanged"}                               # 다시 해도 같다
    skill = root / ".claude" / "skills" / "minionto-authoring" / "SKILL.md"
    skill.write_text("직접 고친 내용", encoding="utf-8")
    assert [c.status for c in claude.plan(file, root=root, style="per_action", command="uv run minionto")
            if c.path == skill] == ["skipped"]
    assert skill.read_text(encoding="utf-8") == "직접 고친 내용"


def test_init_command_and_dry_run(project, capsys):
    root, file = project
    assert main(["claude", "init", str(file), "--root", str(root), "--dry-run"]) == 0
    out = capsys.readouterr().out
    assert "mcpServers" in out and "dry-run" in out and not (root / ".mcp.json").exists()
    assert main(["claude", "init", str(file), "--root", str(root)]) == 0
    out = capsys.readouterr().out
    assert "export MINIONTO_LIBRARY_TOKEN=$(minionto token issue --sub agent-01 --role <역할> --type agent" in out
    assert "사서, AI비서" in out                                                     # 에이전트가 실행할 수 있는 Action 의 역할
    assert "권한 경계가 아닙니다" in out and (root / ".mcp.json").exists()


def test_hook_validates_after_an_edit(project, capsys, monkeypatch):
    root, file = project
    edited = {"tool_name": "Edit", "tool_input": {"file_path": str(file)}}
    assert claude.hook(file, edited) is None                                        # 문제가 없으면 조용하다
    assert claude.hook(file, {"tool_input": {"file_path": str(root / "README.md")}}) is None
    file.write_text(file.read_text(encoding="utf-8").replace("target: Book", "target: Bok", 1), encoding="utf-8")
    out = claude.hook(file, edited)
    assert out["hookSpecificOutput"]["hookEventName"] == "PostToolUse" and "Bok" in out["hookSpecificOutput"]["additionalContext"]
    assert claude.hook(file, {"tool_input": {"file_path": str(file.parent / "functions.py")}}) == out
    file.write_text("ontology: [", encoding="utf-8")
    assert "YAML 문법 오류" in claude.hook(file, edited)["hookSpecificOutput"]["additionalContext"]
    monkeypatch.setattr("sys.stdin", io.StringIO(json.dumps(edited)))
    assert main(["claude", "hook", str(file)]) == 0 and "additionalContext" in capsys.readouterr().out
