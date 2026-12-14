# 변경 기록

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
