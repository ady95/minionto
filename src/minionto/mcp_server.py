"""MiniOnto MCP 서버 — 에이전트 도구(agent.py)를 Model Context Protocol 로 내보낸다

    MINIONTO_TOKEN=<에이전트 토큰> python -m minionto mcp examples/library/ontology.yaml          # stdio
    python -m minionto mcp examples/library/ontology.yaml --http --port 8765                     # Streamable HTTP

- 인증: JWT(auth.py). stdio 는 환경 변수 MINIONTO_TOKEN (서버를 띄운 사람의 자격), HTTP 는 요청마다
  Authorization: Bearer. 토큰이 없거나 틀리면 HTTP 401 — MCP 메시지까지 가지 않는다.
- 도구 목록은 토큰마다 다르다: 실행자의 역할·정책과 토큰 범위(scope)로 거른다.
- 세션: 토큰 ID(jti)가 세션 키다. 읽은 상태·멱등 키·확인 대기를 DB(minionto.agent_sessions)에 두므로
  연결이 바뀌거나 서버가 재시작해도 같은 업무를 이어 간다.
- 업무 ID: 토큰 하나를 여러 업무(대화)에 쓰려면 업무 ID 를 준다. 세션 키가 <토큰 ID>:<업무 ID> 가 되어
  읽은 상태·멱등 키·호출 한도가 업무마다 따로 간다. stdio 는 --task(new 면 서버를 띄울 때마다 새 업무) 또는
  환경 변수 MINIONTO_TASK, HTTP 는 요청 헤더 X-Minionto-Task.
- 확인: --confirm 이면 run_action 은 미리보기만 돌려주고 실행은 사람이 한다(minionto agent confirm).
  --confirm elicit 이면 MCP 입력 요청(elicitation)으로 그 자리의 사용자에게 미리보기를 보여 주고 묻는다.
  클라이언트가 입력 요청을 지원하지 않으면 앞의 방식으로 남는다.
- 도구 형식: 기본은 범용 6개. --style per_action 이면 run_action·check_action 대신 Action 마다 도구 하나.
- 결과: 에이전트 도구의 JSON 을 text 와 structuredContent 로 함께 보내고, 실패면 isError=true.
- 리소스 minionto://context (이 실행자의 컨텍스트), 프롬프트 ontology_agent (업무 원칙).
"""

from __future__ import annotations

import json
import os
import uuid
from pathlib import Path
from typing import Any

import anyio
import mcp_types as types
from mcp.server.lowlevel import Server
from mcp.shared.exceptions import NoBackChannelError

from .agent import AgentSession, SessionRunner, task_key
from .auth import AuthError, JwtAuth, Principal
from .objects import OntologyClient
from .policy import PolicyError

# 도구 → 필요한 토큰 범위 (auth.SCOPES)
TOOL_SCOPES = {"find_objects": "objects:read", "get_object": "objects:read", "list_actions": "objects:read",
               "check_action": "objects:read", "call_function": "functions:call", "run_action": "actions:apply"}
READ_ONLY = {"find_objects", "get_object", "list_actions", "check_action", "call_function"}
# isError=false 인 결과 — 업무상 정상적으로 끝난 것 (승인 대기·확인 대기·입력 필요 포함)
OK = {"ok", "ready", "preview", "completed", "replayed", "approval_required", "confirmation_required", "needs_input"}

GUIDELINES = """온톨로지(MiniOnto) 도구를 쓰는 원칙 (어떤 업무인지는 온톨로지 설명을 본다):
- 데이터는 도구로 확인하고 추측하지 않는다. 도구 결과에 없는 값을 지어내지 않는다.
- 무엇을 바꾸기 전에는 get_object 로 대상을 읽고, check_action 이나 list_actions 로 지금 할 수 있는지 확인한다.
- 도구 결과의 next_step 을 따른다. 권한이 없거나 규칙상 안 되는 일은 우회하지 말고 이유를 설명한다.
- 사용자에게는 한국어로 짧게, 무엇을 했고 무엇이 남았는지 답한다."""


class BearerAuth:
    """HTTP 요청의 Bearer 토큰을 검증하는 ASGI 미들웨어. 통과하면 scope['state']['principal']"""

    def __init__(self, app, auth: JwtAuth, path: str = "/mcp"):
        self.app, self.auth, self.path = app, auth, path

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http" and scope["path"].startswith(self.path):
            header = dict(scope.get("headers") or {}).get(b"authorization", b"").decode()
            try:
                if not header.lower().startswith("bearer "):
                    raise AuthError("Authorization: Bearer <토큰> 헤더가 필요합니다")
                principal = self.auth.authenticate(header[7:].strip())
            except AuthError as e:
                body = json.dumps({"error": "unauthorized", "detail": str(e)}, ensure_ascii=False).encode()
                await send({"type": "http.response.start", "status": 401,
                            "headers": [(b"content-type", b"application/json"),
                                        (b"www-authenticate", b'Bearer realm="minionto"')]})
                await send({"type": "http.response.body", "body": body})
                return
            state = scope.setdefault("state", {})
            state["principal"] = principal
            state["task"] = dict(scope.get("headers") or {}).get(b"x-minionto-task", b"").decode() or None
        await self.app(scope, receive, send)


class MiniOntoMCP:
    def __init__(self, ontology: str | Path, *, auth: JwtAuth | None = None, url: str | None = None,
                 today: str | None = None, confirm: bool | str = False, stdio_token: str | None = None,
                 client: OntologyClient | None = None, task: str | None = None, style: str = "generic",
                 max_calls: int | None = None):
        """client: 테스트·예제용 — 주면 요청마다 연결을 새로 열지 않고 이 클라이언트(바깥 트랜잭션)를 쓴다
        task: stdio 의 업무 ID. "new" 면 이 서버 인스턴스마다 새 업무, 없으면 토큰 하나가 업무 하나
        style: generic(도구 6개) · per_action(Action 마다 도구 하나)"""
        if style not in ("generic", "per_action"):
            raise ValueError("style 은 generic 또는 per_action 입니다")
        self.path, self.url, self.today, self.confirm = Path(ontology), url, today, confirm
        self.shared, self.style = client, style
        self.task = uuid.uuid4().hex[:12] if task == "new" else task
        task_key("x", self.task)                          # 형식 검사
        if confirm not in (False, True, "manual", "elicit"):
            raise ValueError("confirm 은 manual 또는 elicit 입니다")
        self.elicit = confirm == "elicit"                 # 확인을 MCP 입력 요청으로 받는다
        kw = {"confirm": bool(confirm)} | ({"max_calls": max_calls} if max_calls else {})
        self.runner = (SessionRunner(client=client, **kw) if client is not None
                       else SessionRunner(self.path, url=url, today=today, **kw))
        from dotenv import load_dotenv
        load_dotenv()
        self.auth = auth or JwtAuth()
        self.stdio_principal: Principal | None = None
        if stdio_token is not None:                       # stdio: 서버를 띄울 때 한 번 인증 (실패하면 시작하지 않음)
            self.stdio_principal = self.auth.authenticate(stdio_token)
        self.name = self.runner.ontology_name()           # 세션 테이블도 준비한다

    # ------------------------------------------------------------------ 공통
    def _client(self):
        return self.runner.client()

    def principal(self, ctx) -> Principal:
        req = getattr(ctx, "request", None)
        if req is not None:
            p = getattr(req, "state", None) and getattr(req.state, "principal", None)
            if p is None:
                raise AuthError("인증되지 않은 요청입니다")
            return p
        if self.stdio_principal is None:
            raise AuthError("stdio 서버에 MINIONTO_TOKEN 이 없습니다")
        return self.stdio_principal

    def task_of(self, ctx) -> str | None:
        """이 요청의 업무 ID — HTTP 는 헤더, stdio 는 서버를 띄울 때 정한 값"""
        req = getattr(ctx, "request", None)
        if req is not None:
            return getattr(getattr(req, "state", None), "task", None)
        return self.task

    @staticmethod
    def session_key(p: Principal, task: str | None = None) -> str:
        return task_key(p.token_id or f"{p.actor['id']}:local", task)

    def scope_of(self, c: OntologyClient, name: str) -> str | None:
        """도구에 필요한 토큰 범위. Action 이름으로 부르는 도구(per_action)는 실행 범위가 필요하다"""
        return TOOL_SCOPES.get(name) or ("actions:apply" if name in c.onto.actions else None)

    # ------------------------------------------------------------------ 도구 (동기, 스레드에서 실행)
    def list_tools(self, p: Principal) -> list[types.Tool]:
        with self._client() as c:
            s = AgentSession(c, p.actor)
            out = []
            for t in s.tools(self.style):
                f = t["function"]
                if not p.has(self.scope_of(c, f["name"])):
                    continue                                    # 토큰 범위 밖 도구는 목록에서부터 뺀다
                ro = f["name"] in READ_ONLY
                desc = f["description"]
                if f["name"] == "call_function":               # args 는 자유 형식이므로 입력 이름을 설명에
                    desc += " 입력: " + "; ".join(
                        f"{n}({', '.join(fn.inputs)})" for n, fn in c.onto.functions.items())
                    if c.onto.functions:                       # 예시도 이 온톨로지의 Function 으로
                        n, fn = next(iter(c.onto.functions.items()))
                        desc += f" — 예: {{name: {n}, args: {{{', '.join(f'{k}: <키>' for k in fn.inputs)}}}}}"
                out.append(types.Tool(
                    name=f["name"], description=desc, input_schema=f["parameters"],
                    annotations=types.ToolAnnotations(read_only_hint=ro, destructive_hint=not ro,
                                                      idempotent_hint=True, open_world_hint=False)))
            return out

    def call_tool(self, p: Principal, name: str, args: dict, task: str | None = None) -> dict:
        try:
            key = self.session_key(p, task)
        except ValueError as e:
            return {"status": "invalid", "messages": [str(e)]}
        with self._client() as c:
            scope = self.scope_of(c, name)
            if scope is None:                                   # 범위를 모르는 이름은 실행하지 않는다
                return {"status": "invalid", "messages": [f"도구 '{name}' 이 없습니다"]}
            if not p.has(scope):
                c.policy.log(p.actor, "deny", "scope", detail={"scope": scope, "tool": name, "via": "mcp"})
                return {"status": "denied", "messages": [f"토큰 범위(scope)에 '{scope}' 가 없습니다"],
                        "next_step": "이 도구는 쓸 수 없습니다. 사용자에게 알리세요."}
        out = self.runner.call(key, p.actor, name, args)
        if out.get("status") == "budget_exceeded" and task is None:
            out["messages"] = [*out.get("messages", []), "이 토큰의 호출이 한 업무로 쌓였습니다. 업무마다 따로 세려면 "
                               "서버를 --task new 로 띄우거나 X-Minionto-Task 헤더로 업무 ID 를 주세요."]
        if out.get("status") in ("ready", "approval_required") and scope != "actions:apply" \
                and not p.has("actions:apply"):                 # 안내가 쓸 수 없는 도구를 가리키지 않게
            out["next_step"] = ("이 토큰에는 실행 권한(actions:apply)이 없습니다. 실행할 수 있다는 판단만 "
                                "사용자에게 전하고, 실행은 권한 있는 사람에게 맡기세요.")
        return out

    async def confirm_by_elicitation(self, ctx, p: Principal, task: str | None, params, out: dict):
        """확인 대기 결과를 그 자리의 사용자에게 묻는다. 물을 수 없으면 그대로 돌려준다 (agent confirm 으로 확인).

        되묻는 길은 연결에 따라 둘이다. 서버가 클라이언트에 요청을 보낼 수 있으면 바로 묻고, 그럴 수 없는 연결
        (요청·응답만 오가는 방식)이면 "입력이 필요하다"는 결과를 돌려준다 — 클라이언트가 답을 붙여 같은 호출을
        다시 보내면, 같은 요청은 같은 확인 토큰을 받으므로 그 답으로 이어서 처리한다."""
        answer = (getattr(params, "input_responses", None) or {}).get("confirm")
        if answer is None:
            try:
                if not ctx.session.check_client_capability(
                        types.ClientCapabilities(elicitation=types.ElicitationCapability())):
                    return out
            except Exception:                             # noqa: BLE001 — 능력을 알 수 없는 연결
                return out
            lines = [f"{c['op']} {c['object_type']}({c['pk']}) "
                     + ", ".join(f"{k}: {v}" for k, v in (c.get("changed") or c.get("values") or {}).items())
                     for c in out.get("changes", [])]
            message = f"에이전트 {p.actor['id']} 가 실행하려는 변경입니다 ({params.name}).\n" + "\n".join(lines)
            schema = {"type": "object", "required": ["confirm"], "properties": {
                "confirm": {"type": "boolean", "title": "실행", "description": "이 변경을 실행합니다", "default": False}}}
            try:
                answer = await ctx.session.elicit_form(message=message, requested_schema=schema,
                                                       related_request_id=ctx.request_id)
            except NoBackChannelError:
                return types.InputRequiredResult(input_requests={"confirm": types.ElicitRequest(
                    params=types.ElicitRequestFormParams(message=message, requested_schema=schema))})
            except Exception:                             # noqa: BLE001 — 클라이언트가 답하지 못했다
                return out
        if getattr(answer, "action", None) not in ("accept", "decline"):
            return out                                      # 취소 — 확인 대기로 남는다
        approve = answer.action == "accept" and bool((answer.content or {}).get("confirm"))
        by = {"id": p.actor["id"], "via": "mcp_elicitation"}   # 누가 눌렀는지는 클라이언트만 안다
        return await anyio.to_thread.run_sync(
            lambda: self.runner.confirm(self.session_key(p, task), p.actor, out["token"], approve=approve, by=by))

    def context(self, p: Principal) -> str:
        with self._client() as c:
            return AgentSession(c, p.actor).context_text()

    # ------------------------------------------------------------------ MCP 서버
    def server(self) -> Server:
        async def on_list_tools(ctx, params):
            p = self.principal(ctx)
            return types.ListToolsResult(tools=await anyio.to_thread.run_sync(self.list_tools, p))

        async def on_call_tool(ctx, params):
            p = self.principal(ctx)
            try:
                task = self.task_of(ctx)
                out = await anyio.to_thread.run_sync(self.call_tool, p, params.name,
                                                     dict(params.arguments or {}), task)
                if self.elicit and out.get("status") == "confirmation_required":
                    out = await self.confirm_by_elicitation(ctx, p, task, params, out)
                    if not isinstance(out, dict):
                        return out                              # 입력이 필요하다는 결과 — 클라이언트가 답을 붙여 다시 부른다
            except (PolicyError, AuthError) as e:
                out = {"status": "denied", "messages": [str(e)]}
            return types.CallToolResult(
                content=[types.TextContent(type="text", text=json.dumps(out, ensure_ascii=False))],
                structured_content=out, is_error=out.get("status") not in OK)

        async def on_list_resources(ctx, params):
            return types.ListResourcesResult(resources=[types.Resource(
                uri="minionto://context", name="context", title="이 실행자의 온톨로지 컨텍스트",
                description="볼 수 있는 객체·속성·링크, 쓸 수 있는 Function, 실행할 수 있는 Action",
                mime_type="text/plain")])

        async def on_read_resource(ctx, params):
            p = self.principal(ctx)
            text = await anyio.to_thread.run_sync(self.context, p)
            return types.ReadResourceResult(contents=[types.TextResourceContents(
                uri=str(params.uri), mime_type="text/plain", text=text)])

        async def on_list_prompts(ctx, params):
            return types.ListPromptsResult(prompts=[types.Prompt(
                name="ontology_agent", title="온톨로지 업무 에이전트",
                description="도구 사용 원칙과 이 실행자의 컨텍스트를 담은 시스템 지침")])

        async def on_get_prompt(ctx, params):
            p = self.principal(ctx)
            text = GUIDELINES + "\n\n# 온톨로지\n" + await anyio.to_thread.run_sync(self.context, p)
            return types.GetPromptResult(description="온톨로지 업무 에이전트", messages=[
                types.PromptMessage(role="user", content=types.TextContent(type="text", text=text))])

        instructions = GUIDELINES
        if self.stdio_principal is not None:             # stdio 는 실행자가 정해져 있으므로 컨텍스트까지
            instructions += "\n\n# 온톨로지\n" + self.context(self.stdio_principal)
        from . import __version__
        return Server(f"minionto-{self.name}", version=__version__, instructions=instructions,
                      on_list_tools=on_list_tools, on_call_tool=on_call_tool,
                      on_list_resources=on_list_resources, on_read_resource=on_read_resource,
                      on_list_prompts=on_list_prompts, on_get_prompt=on_get_prompt)

    async def run_stdio(self) -> None:
        from mcp.server.stdio import stdio_server
        server = self.server()
        async with stdio_server() as (read, write):
            await server.run(read, write, server.create_initialization_options())

    def http_app(self, host: str = "127.0.0.1"):
        """Streamable HTTP 앱. 세션 상태는 DB 에 있으므로 무상태(stateless)로 둔다"""
        app = self.server().streamable_http_app(stateless_http=True, json_response=True, host=host)
        return BearerAuth(app, self.auth)


def stdio_main(ontology: str, *, today: str | None = None, confirm: bool | str = False, task: str | None = None,
               style: str = "generic", max_calls: int | None = None) -> None:
    token = os.getenv("MINIONTO_TOKEN")
    if not token:
        raise SystemExit("MINIONTO_TOKEN 환경 변수에 에이전트 토큰을 넣으세요 (python -m minionto token issue ...)")
    task = task or os.getenv("MINIONTO_TASK") or None
    anyio.run(MiniOntoMCP(ontology, today=today, confirm=confirm, stdio_token=token, task=task, style=style,
                          max_calls=max_calls).run_stdio)


__all__ = ["MiniOntoMCP", "BearerAuth", "TOOL_SCOPES", "stdio_main"]
