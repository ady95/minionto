<p align="center">
  <img src="docs/assets/minionto-logo.svg" alt="MiniOnto — 객체 노드 셋이 링크로 이어지고 한 링크가 Action 화살표로 뻗는 로고" width="640" />
</p>

<p align="center">
  <strong>업무 세계를 YAML 로 선언하면, 조회부터 검증된 실행까지 엔진이 처리합니다.</strong>
</p>

<p align="center">
  <a href="https://www.python.org/">
    <img alt="Python 3.11+" src="https://img.shields.io/badge/python-3.11%2B-3776ab.svg?logo=python&logoColor=white">
  </a>
  <a href="https://www.postgresql.org/">
    <img alt="PostgreSQL" src="https://img.shields.io/badge/database-PostgreSQL-4169e1.svg?logo=postgresql&logoColor=white">
  </a>
  <a href="https://github.com/ady95/minionto/blob/main/LICENSE">
    <img alt="License MIT" src="https://img.shields.io/badge/license-MIT-green.svg">
  </a>
  <img alt="Status alpha" src="https://img.shields.io/badge/status-alpha%20v0.1-orange.svg">
</p>

<p align="center">
  <a href="#설치">설치</a> ·
  <a href="#빠르게-써-보기">빠르게 써 보기</a> ·
  <a href="#제공-기능">제공 기능</a> ·
  <a href="#알려진-제약">알려진 제약</a> ·
  <a href="#개발">개발</a>
</p>

---

**MiniOnto**는 객체(Object)·관계(Link)·계산(Function)·업무 변경(Action)을 **YAML 정의** 하나로 선언하고, 범용 엔진이 그 정의를 읽어 PostgreSQL 위에서 실행하는 교육·연구용 경량 온톨로지 엔진입니다. 사람·웹 화면·AI 에이전트가 모두 같은 정의를 거쳐 데이터를 읽고 바꿉니다.

> 무엇을 확인하고, 누가 하며, 언제 사람이 개입하고, 무엇을 바꾸는지를 한곳에 적는다.

MiniOnto 와 그 YAML 문법은 자체 설계입니다. 팔란티어(Palantir)의 공개 문서가 설명하는 운영형 온톨로지 개념을 공부하려고 만들었으며, 팔란티어의 공식 문법이나 내부 구현이 아니고 팔란티어와 관계가 없습니다.

상태는 v0.1(알파)입니다. 교육·연구용이며 운영 환경에 쓰는 것을 권하지 않습니다. [알려진 제약](#알려진-제약)을 먼저 읽어 주세요.

## 주요 기능

- **업무 용어로 조회** — 테이블·컬럼·조인 키 대신 객체·속성·링크 이름으로 묻고, 엔진이 SQL 로 번역합니다.
- **선언된 Action 실행** — 권한, 실행 조건, 승인, 변경, 이벤트, 감사 기록을 한 트랜잭션으로 처리합니다.
- **상태 전이 강제** — 정의에 없는 상태 변경을 막고, 동시 변경을 감지합니다.
- **사람의 통제** — 행·속성 권한 정책, 직무 분리 승인, 해시 체인 감사 로그를 제공합니다.
- **AI 에이전트 연동** — 같은 정의에서 에이전트 도구 6개와 MCP 서버가 나오고, 에이전트도 같은 규칙을 거칩니다.
- **외부 공개** — 버전 Registry, REST API, 타입이 있는 Python SDK 생성기를 제공합니다.

## 동작 방식

```mermaid
flowchart LR
    Y[ontology.yaml<br/>functions.py] --> V[검증<br/>문법 · 참조 · DB 대조]
    V --> E[MiniOnto 엔진]
    P[Python · CLI] --> E
    R[REST API · SDK] --> E
    M[MCP · AI 에이전트] --> E
    E -->|조회: 객체 · 링크 → SQL| D[(PostgreSQL)]
    E -->|Action: 한 트랜잭션| D
    D --- T[업무 테이블 +<br/>승인 · 아웃박스 · 감사]
```

## 설치

Python 3.11 이상과 PostgreSQL 이 필요합니다. 아직 PyPI 에 올리지 않았으므로 저장소에서 설치합니다.

```bash
pip install "minionto @ git+https://github.com/ady95/minionto"
pip install "minionto[all] @ git+https://github.com/ady95/minionto"   # 선택 기능 전부
```

| 선택 기능 | 내용 |
|---|---|
| (기본) | 정의 검증, 조회, Function, Action, 상태 머신, 권한 정책, 아웃박스, 감사 로그, 구독, Registry |
| `api` | REST API 서버(`minionto serve`), JWT 토큰(`minionto token`) |
| `sdk` | 원격 클라이언트(`minionto.sdk`), URL 에서 SDK 생성 |
| `llm` | OpenAI 호환 API 로 에이전트 도구 호출(`minionto.llm`) |
| `mcp` | MCP 서버(`minionto mcp`) — stdio, Streamable HTTP |
| `semantic` | OWL 매핑, RDF 내보내기, OWL-RL 추론(`minionto mapping`, `minionto reason`) |

## 빠르게 써 보기

[examples/library](examples/library) 에 회원·도서·대출로 이루어진 가장 작은 예제가 있습니다.

```bash
createdb library && psql library -f examples/library/schema.sql
export LIBRARY_DATABASE_URL=postgresql://localhost/library      # 또는 .env 파일에

minionto validate examples/library/ontology.yaml --db    # 문법 → 참조 → DB 대조
minionto describe examples/library/ontology.yaml --db    # 객체·링크·Action 요약
```

정의는 이렇게 생겼습니다 ([전체](examples/library/ontology.yaml)).

```yaml
actions:
  lend_book:
    display_name: 도서 대출
    target: Book
    parameters:
      member: { type: object, object_type: Member }
    preconditions:                       # 업무 규칙: 실패하면 message 를 돌려준다
      - message: 회원의 대출 권수가 한도에 찼습니다.
        check: { function: can_borrow, args: { member: $params.member } }
    permission:                          # 누가 실행할 수 있는가
      roles: [사서, AI비서]
      actor_types: [human, agent]
    edits:                               # 무엇을 바꾸는가 (한 트랜잭션)
      - update: target
        set: { status: 대출중 }
      - create: Loan
        values: { member_id: $params.member, book_id: $target.book_id, loaned_at: $today }
    emits: [book_lent]                   # 실행 후 발행할 이벤트 (아웃박스)
```

Python 에서는 테이블·컬럼·조인 키 대신 객체·속성·링크 이름을 씁니다.

```python
from minionto import OntologyClient

onto = OntologyClient.open("examples/library/ontology.yaml")

books = onto.objects("Book").where(status="대출가능").order_by("title")
print(books.sql())                       # 생성된 SQL
books.all()

librarian = {"id": "U001", "role": "사서", "type": "human"}
res = onto.actions.apply("lend_book", "B002", actor=librarian,
                         params={"member": "M001"}, dry_run=True)   # 미리보기 후 롤백
res.status, res.messages, res.changes
```

`.env` 는 현재 폴더에서 위로 올라가며 처음 만나는 파일을 읽습니다. 이미 설정된 환경변수는 덮어쓰지 않습니다.

## 제공 기능

| 영역 | 모듈 | 내용 |
|---|---|---|
| 정의·검증 | `metamodel` `validator` `db` | YAML DSL(Pydantic), 참조 무결성 검사, 실제 DB 스키마 대조, JSON Schema 생성 |
| 조회 | `objects` `query` | 지연 실행 객체 집합, 조건식 → SQL, 링크 탐색(`pivot`), 정렬·집계·페이지 |
| 계산 | `functions` | 계약은 YAML, 계산은 Python. 입력 변환과 반환 타입 검사 |
| 실행 | `actions` `states` | 권한 → 입력 → 잠금 → 실행 조건 → 승인 → 변경 → 이벤트·감사를 한 트랜잭션으로. 상태 전이 강제, 멱등 키, 재시도 |
| 통제 | `auth` `policy` `audit` | JWT·scope, 행·속성 정책, 승인 워크플로, 해시 체인 감사 로그 |
| 연동 | `outbox` `subscriptions` | 아웃박스 발송 작업자, 이벤트 구독으로 후속 Action 실행 |
| 공개 | `registry` `api` `sdk` `codegen` | 버전 등록·비교·활성화·롤백, REST API, 타입 있는 Python SDK 생성 |
| AI 에이전트 | `agent` `llm` `mcp_server` | 실행자별 컨텍스트와 도구 6개, 도구 호출 루프, MCP 서버 |
| 의미 모델 | `semantic` `reasoning` | OWL ↔ 운영형 매핑, RDF 내보내기, OWL-RL 추론 |

명령줄 도구는 `minionto --help` 로 볼 수 있습니다. `python -m minionto` 로도 실행됩니다.

엔진은 도메인 DB 에 `minionto` 스키마를 만들어 승인 요청·아웃박스·감사 기록 등을 둡니다. 업무 데이터와 같은 DB 에 두어야 변경과 기록을 한 트랜잭션으로 묶을 수 있기 때문입니다.

## 알려진 제약

- 기본키는 단일 속성만 지원하고, 링크에는 속성을 둘 수 없습니다.
- 정의 하나는 데이터베이스 하나만 다룹니다.
- 조건식에 산술식이나 속성끼리의 비교를 쓸 수 없습니다. Function 으로 분리해야 합니다.
- SQL 로 DB 를 직접 바꾸는 변경은 엔진이 막지 못합니다.
- 토큰은 공유 비밀키(HS256)로 직접 발급하며 폐기 목록이 없습니다.
- API 는 요청마다 DB 연결을 새로 엽니다.

## 개발

```bash
uv sync --all-extras
uv run pytest
uv run minionto schema -o schema/minionto.schema.json    # 메타모델을 바꿨다면 JSON Schema 를 다시 생성
```

지금 이 저장소의 테스트는 DB 없이 도는 것(정의 검증, 예제, 모듈 불러오기)만 있습니다. DB 를 쓰는 기능의 테스트는 차례로 추가할 예정입니다.

## 라이선스

[MIT](LICENSE)
