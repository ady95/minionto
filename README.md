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
  <a href="#지원하는-db">
    <img alt="SQLite · PostgreSQL" src="https://img.shields.io/badge/database-SQLite%20%C2%B7%20PostgreSQL-4169e1.svg">
  </a>
  <a href="https://github.com/ady95/minionto/blob/main/LICENSE">
    <img alt="License MIT" src="https://img.shields.io/badge/license-MIT-green.svg">
  </a>
  <img alt="Status alpha" src="https://img.shields.io/badge/status-alpha%20v0.2-orange.svg">
</p>

<p align="center">
  <a href="#설치">설치</a> ·
  <a href="#빠르게-써-보기">빠르게 써 보기</a> ·
  <a href="#제공-기능">제공 기능</a> ·
  <a href="#지원하는-db">지원하는 DB</a> ·
  <a href="#알려진-제약">알려진 제약</a> ·
  <a href="#개발">개발</a>
</p>

---

**MiniOnto**는 객체(Object)·관계(Link)·계산(Function)·업무 변경(Action)을 **YAML 정의** 하나로 선언하고, 범용 엔진이 그 정의를 읽어 SQLite 나 PostgreSQL 위에서 실행하는 교육·연구용 경량 온톨로지 엔진입니다. 사람·웹 화면·AI 에이전트가 모두 같은 정의를 거쳐 데이터를 읽고 바꿉니다.

> 무엇을 확인하고, 누가 하며, 언제 사람이 개입하고, 무엇을 바꾸는지를 한곳에 적는다.

MiniOnto 와 그 YAML 문법은 자체 설계입니다. 팔란티어(Palantir)의 공개 문서가 설명하는 운영형 온톨로지 개념을 공부하려고 만들었으며, 팔란티어의 공식 문법이나 내부 구현이 아니고 팔란티어와 관계가 없습니다.

상태는 v0.2(알파)입니다. 교육·연구용이며 운영 환경에 쓰는 것을 권하지 않습니다. [알려진 제약](#알려진-제약)을 먼저 읽어 주세요.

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
    E -->|조회: 객체 · 링크 → SQL| D[(SQLite · PostgreSQL)]
    E -->|Action: 한 트랜잭션| D
    D --- T[업무 테이블 +<br/>승인 · 아웃박스 · 감사]
```

## 설치

Python 3.11 이상이 필요합니다. SQLite 는 Python 에 들어 있으므로 따로 설치할 것이 없고, PostgreSQL 을 쓰려면 `postgres` 선택 기능을 함께 설치합니다. 아직 PyPI 에 올리지 않았으므로 저장소에서 설치합니다.

```bash
pip install "minionto @ git+https://github.com/ady95/minionto"             # 엔진 (SQLite 로 바로 쓸 수 있음)
pip install "minionto[postgres] @ git+https://github.com/ady95/minionto"   # + PostgreSQL 드라이버
pip install "minionto[all] @ git+https://github.com/ady95/minionto"        # 선택 기능 전부
```

| 선택 기능 | 내용 |
|---|---|
| (기본) | 정의 검증, 조회, Function, Action, 상태 머신, 권한 정책, 아웃박스, 감사 로그, 구독, Registry |
| `postgres` | PostgreSQL 드라이버(psycopg). PostgreSQL 에 연결할 때만 필요합니다 |
| `api` | REST API 서버(`minionto serve`), JWT 토큰(`minionto token`) |
| `sdk` | 원격 클라이언트(`minionto.sdk`), URL 에서 SDK 생성 |
| `llm` | OpenAI 호환 API 로 에이전트 도구 호출(`minionto.llm`) |
| `mcp` | MCP 서버(`minionto mcp`) — stdio, Streamable HTTP |
| `semantic` | OWL 매핑, RDF 내보내기, OWL-RL 추론(`minionto mapping`, `minionto reason`) |

## 빠르게 써 보기

[examples/library](examples/library) 에 도서관 예제가 있습니다. 회원·도서·대출에 태그(다대다 링크)와 알림 기록을 더해, 상태 머신·승인·권한 정책·구독까지 엔진의 기능을 한 번씩 쓰도록 만든 정의입니다.

저장소를 받은 폴더에서 실행합니다. 먼저 예제 테이블과 데이터를 SQLite 파일로 만듭니다.

```bash
python -c "import sqlite3, pathlib; sqlite3.connect('library.db').executescript(pathlib.Path('examples/library/schema.sqlite.sql').read_text(encoding='utf-8'))"
export LIBRARY_DATABASE_URL=sqlite:///library.db         # 또는 .env 파일에

minionto validate examples/library/ontology.yaml --db    # 문법 → 참조 → DB 대조
minionto describe examples/library/ontology.yaml --db    # 객체·링크·Action 요약
```

PostgreSQL 로 해 보려면 DB 를 만드는 부분만 바꿉니다. 정의 파일과 나머지 명령은 그대로입니다.

```bash
createdb library && psql library -f examples/library/schema.sql
export LIBRARY_DATABASE_URL=postgresql://localhost/library
```

정의는 이렇게 생겼습니다 (줄여서 옮긴 것, [전체](examples/library/ontology.yaml)).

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

엔진은 도메인 DB 안에 승인 요청·아웃박스·감사 기록 등을 담는 전용 테이블을 만듭니다(PostgreSQL 은 `minionto` 스키마, SQLite 는 이름이 `minionto_` 로 시작하는 테이블). 업무 데이터와 같은 DB 에 두어야 변경과 기록을 한 트랜잭션으로 묶을 수 있기 때문입니다.

## 지원하는 DB

접속 URL 의 앞부분으로 DB 를 고릅니다. 정의 파일(YAML)과 Python·CLI·API 사용법은 두 DB 에서 같습니다.

| | SQLite | PostgreSQL |
|---|---|---|
| 접속 URL | `sqlite:///library.db` (상대 경로), `sqlite:////절대/경로.db` | `postgresql://사용자:비밀번호@호스트:5432/DB` |
| 설치 | 추가 설치 없음 (SQLite 3.35 이상) | `minionto[postgres]` |
| 알맞은 용도 | 학습, 시제품, 혼자 쓰는 도구, 테스트 | 여러 사용자·여러 작업자가 동시에 쓰는 환경 |
| 동시 쓰기 | DB 전체에 한 번에 하나. 다른 쓰기는 `lock_timeout` 만큼 기다리다 실패합니다 | 행 단위 잠금 |
| 아웃박스·구독 작업자 | 하나만 실행하세요 | 여러 개를 함께 실행할 수 있습니다 |
| 엔진 테이블 | `minionto_action_log` 처럼 이름 앞에 붙임 | `minionto.action_log` 처럼 스키마로 구분 |
| 날짜·시각·boolean | 타입이 없어 문자열·1/0 으로 저장하고, 엔진이 속성 타입에 맞춰 바꿔 돌려줍니다 | DB 타입 그대로 |
| `decimal` | 실수로 저장됩니다. 유효 숫자 15자리까지만 정확합니다 | `numeric` 그대로 정확 |
| 엔진이 기록하는 시각 | UTC, 밀리초 단위 | 시간대 포함, 마이크로초 단위 |

SQLite 를 쓸 때 더 알아 둘 것:

- DB 파일은 미리 있어야 합니다. `sqlite:///:memory:` 는 연결할 때마다 빈 DB 가 생기므로 받지 않습니다.
- 다른 쓰기가 잠금을 잡고 있어 Action 이 실패하면, 그 실패는 감사 기록에 남지 않습니다(기록도 쓰기이기 때문). 호출한 쪽에는 재시도할 수 있는 오류로 전달됩니다.
- Function 안에서 SQL 을 직접 쓰면(`ctx.sql()`) 그 SQL 은 해당 DB 의 문법을 따라야 합니다. 객체·링크 조회만 쓰는 Function 은 두 DB 에서 그대로 동작합니다.
- 금액처럼 정밀도가 중요한 `decimal` 값을 다룬다면 PostgreSQL 을 쓰세요.

## 알려진 제약

- 기본키는 단일 속성만 지원하고, 링크에는 속성을 둘 수 없습니다.
- 정의 하나는 데이터베이스 하나만 다룹니다.
- 조건식에 산술식이나 속성끼리의 비교를 쓸 수 없습니다. Function 으로 분리해야 합니다.
- SQL 로 DB 를 직접 바꾸는 변경은 엔진이 막지 못합니다.
- 토큰은 공유 비밀키(HS256)로 직접 발급하며 폐기 목록이 없습니다.
- API 는 요청마다 DB 연결을 새로 엽니다.
- SQLite 에는 동시 쓰기·`decimal` 정밀도 등의 제약이 더 있습니다. [지원하는 DB](#지원하는-db)를 보세요.

## 개발

```bash
uv sync --all-extras
uv run pytest
uv run minionto schema -o schema/minionto.schema.json    # 메타모델을 바꿨다면 JSON Schema 를 다시 생성
```

`uv run pytest` 만 실행하면 모든 테스트가 SQLite 로 돕니다(테스트마다 임시 파일을 만들어 씁니다). PostgreSQL 접속 정보를 주면 DB 를 쓰는 테스트가 두 DB 에서 한 번씩 돌고, 두 DB 가 같은 답을 내는지 비교하는 테스트도 함께 돕니다.

```bash
MINIONTO_TEST_PG_URL=postgresql://user:pw@localhost:5432/postgres uv run pytest
```

- 이 URL 의 DB 는 건드리지 않습니다. 같은 서버에 임시 DB(`minionto_test_…`)를 만들어 쓰고 끝나면 지우므로, 계정에 `CREATE DATABASE` 권한이 필요합니다.
- 테스트는 모두 [도서관 예제](examples/library)를 대상으로 하며, 테스트마다 예제 DB 를 처음 상태로 되돌립니다.
- DB 에 따라 달라지는 코드는 [src/minionto/backends](src/minionto/backends) 와 `sqlbuild` 의 방언(Dialect)에만 둡니다. 나머지 모듈에는 특정 DB 의 SQL 문법을 쓰지 않습니다.
- [tests/golden](tests/golden) 에는 엔진이 만들어 내는 SQL 의 기준 파일이 DB 별로 있습니다. 엔진 내부를 고쳤는데 SQL 이 달라지면 테스트가 실패합니다. 의도한 변경이라면 `MINIONTO_UPDATE_GOLDEN=1` 을 붙여 다시 만들고, 바뀐 내용을 diff 로 확인한 뒤 함께 커밋합니다.

## 라이선스

[MIT](LICENSE)
