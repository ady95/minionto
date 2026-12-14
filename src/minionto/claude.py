"""Claude Code 연동 — 프로젝트에 MCP 서버·권한·Skill·하위 에이전트 설정을 만든다

    minionto claude init examples/library/ontology.yaml [--confirm elicit] [--style per_action] [--dry-run]

만드는 것 (프로젝트 폴더 기준):

- .mcp.json                         MCP 서버 항목. 토큰은 쓰지 않고 환경 변수를 가리킨다
- .claude/settings.json             도구·명령 권한, 정의 파일을 고친 뒤 자동으로 검증하는 훅
- .claude/skills/minionto-*/         Skill 두 개 (정의 작성, 도구로 업무 처리)
- .claude/agents/<온톨로지>-clerk.md  이 서버의 도구만 쓰는 하위 에이전트

이미 있는 JSON 파일은 내용을 보존하고 필요한 항목만 더한다. Skill·에이전트 파일은 내용이 다르면 건드리지 않는다(--force).

명령줄(CLI)은 권한 경계가 아니다. --actor 는 스스로 적는 값이고 인증이 없다. 여기서 만드는 거부 규칙은 실수를 막는
장치일 뿐이다. 에이전트에게 실제 업무를 맡길 때는 MCP 서버를 다른 계정·호스트에서 띄우거나, 여기서 만드는
하위 에이전트(이 서버의 도구만 쓴다)를 쓴다.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from importlib import resources
from pathlib import Path
from typing import Any

from .loader import OntologyLoadError, load
from .validator import validate

READ_TOOLS = ["find_objects", "get_object", "call_function", "list_actions", "check_action"]
# 명령줄: 읽기·검증·미리보기는 허용, 실제로 바꾸는 것은 거부 (사람이 직접 한다)
CLI_ALLOW = ["validate", "describe", "states", "query", "available", "history", "audit", "schema", "call", "run",
             "registry diff", "registry history", "approvals list", "agent pending"]
CLI_DENY = ["run *--commit*", "approvals decide *", "agent confirm *", "registry activate *", "registry register *",
            "outbox requeue *", "token *"]
PROGRAMS = ["minionto", "python -m minionto"]
MAX_CALLS = 200                 # 대화 하나의 도구 호출 한도 (엔진 기본값 30 은 짧은 업무 하나를 기준으로 한 값이다)


@dataclass
class Change:
    path: Path
    status: str                 # created · updated · unchanged · skipped
    text: str = ""

    def __str__(self) -> str:
        label = {"created": "만듦", "updated": "고침", "unchanged": "그대로", "skipped": "건너뜀(내용이 다름, --force)"}
        return f"{label[self.status]:6s} {self.path.as_posix()}"


def server_name(name: str) -> str:
    """MCP 서버 이름 — 글자·숫자·-·_ 만 쓴다"""
    return re.sub(r"[^A-Za-z0-9_-]", "-", name) or "minionto"


def _template(*parts: str) -> str:
    return resources.files("minionto").joinpath("templates", "claude", *parts).read_text(encoding="utf-8")


def _merge_list(target: dict, key: str, items: list[str]) -> None:
    have = target.setdefault(key, [])
    have.extend(i for i in items if i not in have)


def mcp_entry(file: str, *, name: str, confirm: str | None, style: str, command: str) -> dict:
    program, *prefix = command.split()
    # 대화마다 새 업무 — 호출 한도·멱등 키가 대화 단위가 된다. 대화는 길어지므로 한도를 넉넉히 둔다
    args = [*prefix, "mcp", file, "--task", "new", "--max-calls", str(MAX_CALLS)]
    if confirm:
        args += ["--confirm", confirm]
    if style != "generic":
        args += ["--style", style]
    return {"command": program, "args": args, "env": {"MINIONTO_TOKEN": "${" + token_env(name) + "}"}}


def token_env(name: str) -> str:
    return "MINIONTO_" + re.sub(r"[^A-Z0-9]", "_", name.upper()) + "_TOKEN"


def settings_patch(settings: dict, *, name: str, file: str, action_tools: list[str], command: str,
                   per_action: bool = False) -> dict:
    perms = settings.setdefault("permissions", {})
    tool = f"mcp__{name}__"
    reads = [t for t in READ_TOOLS if not (per_action and t == "check_action")]
    _merge_list(perms, "allow", [tool + t for t in reads]
                + [f"Bash({p} {c} *)" for p in PROGRAMS for c in CLI_ALLOW])
    _merge_list(perms, "ask", [tool + t for t in action_tools])           # 실행 도구는 매번 묻는다
    _merge_list(perms, "deny", [f"Bash({p} {c})" for p in PROGRAMS for c in CLI_DENY] + ["Read(./.env)", "Read(./.env.*)"])
    hook = {"type": "command", "command": f"{command} claude hook {file}"}
    groups = settings.setdefault("hooks", {}).setdefault("PostToolUse", [])
    if not any(h.get("command") == hook["command"] for g in groups for h in g.get("hooks", [])):
        groups.append({"matcher": "Edit|Write", "hooks": [hook]})
    return settings


def plan(file: str | Path, *, root: str | Path = ".", confirm: str | None = None, style: str = "generic",
         command: str = "minionto", force: bool = False) -> list[Change]:
    """만들거나 고칠 파일 목록 (아직 쓰지 않는다)"""
    root = Path(root).resolve()
    onto = load(file)
    name = server_name(onto.ontology.name)
    try:
        rel = Path(file).resolve().relative_to(root).as_posix()
    except ValueError:
        rel = Path(file).resolve().as_posix()                 # 프로젝트 밖의 정의 파일은 절대 경로로
    action_tools = ["run_action"] if style == "generic" else list(onto.actions)
    out: list[Change] = []

    def as_json(path: Path, patch) -> None:
        old = path.read_text(encoding="utf-8") if path.exists() else None
        try:
            data = json.loads(old) if old and old.strip() else {}
        except json.JSONDecodeError as e:
            raise ValueError(f"{path} 가 JSON 이 아닙니다: {e}") from None
        text = json.dumps(patch(data), ensure_ascii=False, indent=2) + "\n"
        status = "created" if old is None else "unchanged" if json.loads(text) == (json.loads(old) if old.strip() else None) \
            else "updated"
        out.append(Change(path, status, text))

    def as_text(path: Path, text: str) -> None:
        if not path.exists():
            out.append(Change(path, "created", text))
        elif path.read_text(encoding="utf-8") == text:
            out.append(Change(path, "unchanged", text))
        else:
            out.append(Change(path, "updated" if force else "skipped", text))

    def mcp_patch(data: dict) -> dict:
        data.setdefault("mcpServers", {})[name] = mcp_entry(rel, name=name, confirm=confirm, style=style, command=command)
        return data

    as_json(root / ".mcp.json", mcp_patch)
    as_json(root / ".claude" / "settings.json",
            lambda d: settings_patch(d, name=name, file=rel, action_tools=action_tools, command=command,
                                     per_action=style != "generic"))
    for skill in ("minionto-authoring", "minionto-operations"):
        as_text(root / ".claude" / "skills" / skill / "SKILL.md", _template("skills", skill, "SKILL.md"))
    agent = _template("agent.md").replace("{{server}}", name).replace(
        "{{display}}", onto.ontology.display_name or onto.ontology.name)
    as_text(root / ".claude" / "agents" / f"{name}-clerk.md", agent)
    return out


def init(file: str | Path, *, dry_run: bool = False, **kw: Any) -> list[Change]:
    changes = plan(file, **kw)
    if not dry_run:
        for c in changes:
            if c.status in ("created", "updated"):
                c.path.parent.mkdir(parents=True, exist_ok=True)
                c.path.write_text(c.text, encoding="utf-8", newline="\n")
    return changes


def guide(file: str | Path, *, scopes: str = "objects:read,functions:call,actions:apply") -> str:
    """설정을 만든 뒤 사람이 할 일 — 토큰은 파일에 쓰지 않는다"""
    onto = load(file)
    name, env = server_name(onto.ontology.name), token_env(server_name(onto.ontology.name))
    roles = list(dict.fromkeys(r for a in onto.actions.values() if "agent" in a.permission.actor_types
                               for r in a.permission.roles))
    return "\n".join([
        "", "다음 할 일:",
        "1. 에이전트 토큰을 발급해 환경 변수에 넣습니다 (파일에 쓰지 마세요. .env 의 MINIONTO_TOKEN_SECRET 필요).",
        f"     export {env}=$(minionto token issue --sub agent-01 --role <역할> --type agent --scope {scopes} --ttl 8h)",
        f"     (에이전트가 실행할 수 있는 Action 의 역할: {', '.join(roles) or '없음'})",
        f"2. 이 폴더에서 Claude Code 를 시작하고 프로젝트 MCP 서버 '{name}' 를 승인합니다. /mcp 로 연결을 확인합니다.",
        f"3. 업무는 하위 에이전트 '{name}-clerk' 에게 맡기면 이 서버의 도구만 쓰게 됩니다.",
        "", "명령줄은 권한 경계가 아닙니다. 거부 규칙은 실수를 막을 뿐이니, 실제 데이터에서는 MCP 서버를 다른 계정이나 "
        "호스트에서 띄우고(minionto mcp --http) 이쪽에는 범위가 좁은 토큰만 두세요."])


def hook(file: str | Path, payload: dict) -> dict | None:
    """PostToolUse 훅: 정의 파일이나 같은 폴더의 functions.py 를 고쳤으면 검증하고, 문제가 있으면 알린다"""
    edited = (payload.get("tool_input") or {}).get("file_path")
    if not edited:
        return None
    target, edited = Path(file).resolve(), Path(edited).resolve()
    if edited != target and not (edited.parent == target.parent and edited.suffix == ".py"):
        return None
    try:
        issues = [str(i) for i in validate(load(target), base_dir=target.parent).issues]
    except OntologyLoadError as e:
        issues = [f"[ERROR] {p}" for p in e.problems]
    if not issues:
        return None
    text = (f"minionto validate {file} 결과 문제 {len(issues)}건 (DB 대조는 하지 않았습니다):\n" + "\n".join(issues[:30]))
    return {"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": text}}


__all__ = ["Change", "guide", "hook", "init", "mcp_entry", "plan", "server_name", "settings_patch", "token_env"]
