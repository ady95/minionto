# 변경 기록

## 0.3.1

### 추가

- `OntologyClient(..., conn=)`: 이미 열어 둔 연결을 같이 씁니다. 다른 클라이언트의 `client.db` 를 넘기면 두 정의를 한 트랜잭션 안에서 돌리고 함께 롤백할 수 있습니다(초안 정의를 운영 DB 에 대 보는 경우 등). 빌려 쓴 연결은 `close()` 가 닫지 않습니다. `Registry(conn=)` 와 같은 이름입니다.

## 0.3.0

### 추가

- **LangGraph 연동**(`minionto.langgraph`, 선택 기능 `langgraph`). `build_agent` 로 도구를 쓰는 에이전트 그래프를 만들고, `tools_for` · `OntologyTools` 로 직접 만든 그래프에 온톨로지 도구를 넣습니다. 확인 모드는 LangGraph 의 중단·재개로 동작합니다. 예제: `examples/library/agent_chat.py`, `examples/library/loan_requests.py`.
- **Claude Code 연동**(`minionto claude init`). 프로젝트에 MCP 서버 항목, 도구·명령 권한, 편집 후 자동 검증 훅, Skill 두 개, 하위 에이전트를 만듭니다.
- MCP 서버
  - `--task`(또는 `MINIONTO_TASK`, HTTP 는 `X-Minionto-Task` 헤더): 토큰 하나로 여러 업무를 따로 다룹니다. 읽은 상태·멱등 키·호출 한도가 업무마다 따로 갑니다. `--task new` 는 서버를 띄울 때마다 새 업무입니다.
  - `--confirm elicit`: 실행 전에 MCP 입력 요청으로 그 자리의 사용자에게 미리보기를 보여 주고 묻습니다.
  - `--style per_action`: Action 마다 도구 하나.
  - `--max-calls`: 업무 하나의 도구 호출 한도.
- `SessionRunner`(`minionto.agent`): 호출마다 연결을 열고 세션을 불러와 저장합니다. 여러 스레드에서 함께 쓸 수 있습니다.
- CLI `--json`: `validate` `describe` `query` `available` `run` `approvals list`.
- `client.actions.approval(id)`: 승인 요청 하나의 지금 상태.

### 고침

- **MCP 서버의 토큰 범위 검사.** `actions:apply` 범위가 없는 토큰이 도구 이름 자리에 Action 이름을 넣어 호출하면 실행되던 문제를 고쳤습니다. 이제 알 수 없는 도구 이름은 실행하지 않고, Action 이름으로 부르는 도구에는 실행 범위가 필요합니다.
- YAML 문법 오류가 예외 그대로 나오던 것을 정의 오류 형식(행·열 포함)으로 알립니다.

### 알아 둘 것

- 기본 동작은 그대로입니다. 업무 ID 를 주지 않으면 지금까지처럼 토큰 하나가 업무 하나이고, 서버가 다시 떠도 같은 업무를 이어 갑니다. 그 경우 호출 한도(기본 30회)도 토큰 단위로 쌓이므로, 토큰을 여러 대화에 쓴다면 `--task new` 를 쓰세요(`claude init` 은 이 옵션을 넣습니다).
- `minionto mcp --confirm` 은 값 없이 쓰면 전과 같습니다(`manual`).

## 0.2.0

### 추가

- **SQLite 지원.** 접속 URL 을 `sqlite:///파일.db` 로 주면 Python 에 들어 있는 SQLite 로 동작합니다. 조회, Function, Action, 상태 머신, 승인, 권한 정책, 아웃박스, 구독, 감사 로그, Registry, 에이전트 세션, REST API, MCP 서버가 모두 두 DB 에서 같은 정의로 동작합니다. DB 별 차이는 README 의 "지원하는 DB" 를 보세요.
- `OntologyClient.db` — DB 백엔드. `minionto.backends` 에 DB 마다 달라지는 부분(잠금, 시각, JSON, 스키마 조회, 엔진 테이블)을 모았습니다.
- `minionto.sqlbuild` — 엔진이 쓰는 SQL 조립기와 방언(PostgreSQL · SQLite).
- 도서관 예제의 SQLite 스키마(`examples/library/schema.sqlite.sql`). 예제 정의에 다대다 링크·알림 기록·구독을 더했습니다(v0.2.0).
- 두 DB 에서 도는 테스트와 생성 SQL 기준 파일(`tests/golden`).

### 호환되지 않는 변경

- **psycopg 가 기본 의존성에서 빠졌습니다.** PostgreSQL 을 쓰려면 `minionto[postgres]`(또는 `minionto[all]`)로 설치하세요. 없으면 연결할 때 설치 방법을 알려 주는 오류가 납니다.
- `minionto.db.fetch_columns` · `fetch_primary_keys` 를 없앴습니다. `minionto.backends.connect(url)` 로 얻은 백엔드의 `columns()` · `primary_keys()` 를 쓰세요.

### 그대로인 것

- PostgreSQL 에서 엔진이 만들어 실행하는 SQL 은 0.1.0 과 같습니다(감사 사슬 잠금 문의 키를 값 대신 파라미터로 넘기는 한 곳만 표기가 다르고, 잠금 키는 같습니다).
- `OntologyClient.conn` 은 계속 드라이버의 원래 연결(PostgreSQL 이면 psycopg 연결)을 돌려줍니다.

## 0.1.0

- 첫 공개.
