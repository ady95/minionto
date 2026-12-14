---
name: minionto-authoring
description: MiniOnto 온톨로지 정의(ontology.yaml)와 Function 구현(functions.py)을 만들거나 고칠 때 쓴다. 객체·링크·Function·Action·상태 머신·권한 정책을 추가하거나 바꾸는 일, 검증 오류를 고치는 일에 적용한다.
---

# MiniOnto 정의 작성

정의 파일 하나(`ontology.yaml`)가 객체·링크·Function·Action·상태 머신·정책을 선언하고, 엔진이 그대로 실행한다. 고친 뒤에는 반드시 검증한다.

## 순서

1. **읽는다.** 고치기 전에 지금 정의를 본다: `minionto describe <파일> --json`. DB 테이블은 `--db` 를 붙이면 행 수까지 나온다.
2. **고친다.** 아래 문법을 따른다. 필드 이름과 허용 값은 `minionto schema` 가 내는 JSON Schema 가 기준이다.
3. **검증한다.** `minionto validate <파일> --db --json`. `issues` 가 빌 때까지 고친다. 오류의 `path` 가 정의 안의 위치다.
4. **상태 머신을 바꿨으면** `minionto states <파일> <객체 타입> --mermaid` 로 전이를 눈으로 확인한다.
5. **Action 을 바꿨으면** 미리보기로 확인한다: `minionto run <파일> <Action> <대상 키> --actor <id>,<역할>,<유형> -a 키=값 --json`. `--commit` 없이 실행하면 아무것도 바뀌지 않는다.
6. **Registry 를 쓰는 프로젝트면** 등록하기 전에 `minionto registry diff` 로 기존 사용자를 깨는 변경이 있는지 본다.

`--commit`, `approvals decide`, `agent confirm`, `registry activate`, `token issue` 는 사람이 직접 실행한다. 대신 실행하지 않는다.

## 문법 요약

```yaml
ontology: { name: library, version: 0.2.0, display_name: 도서관 }
datasource: { url_env: LIBRARY_DATABASE_URL }        # 접속 URL 이 든 환경 변수 이름
roles: [사서, 회원, AI비서, 시스템]

object_types:
  Book:
    display_name: 도서
    source: { table: books, primary_key: book_id }   # 자동 채번: id_strategy: prefixed_sequence, id_prefix: L
    title_property: title
    properties:
      book_id: { type: string, required: true }
      status:  { type: enum, values: [대출가능, 대출중], required: true }
    state_machine:                                   # 여기 없는 상태 전이는 엔진이 막는다
      property: status
      initial: [대출가능]
      transitions:
        lend_book: { from: 대출가능, to: 대출중 }     # 키는 Action 이름

link_types:
  book_loans: { from: Book, to: Loan, cardinality: one_to_many,
                from_key: book_id, to_key: book_id, forward_name: loans, reverse_name: book }
  book_tags:  { from: Book, to: Tag, cardinality: many_to_many,
                through: { table: book_tags, from_column: book_id, to_column: tag_id },
                forward_name: tags, reverse_name: books }

functions:
  can_borrow:
    inputs:  { member: { type: object, object_type: Member } }
    returns: { type: boolean }
    implementation: functions:can_borrow             # 같은 폴더 functions.py 의 함수

actions:
  lend_book:
    display_name: 도서 대출
    target: Book
    parameters: { member: { type: object, object_type: Member } }
    preconditions:
      - message: 회원의 대출 권수가 한도에 찼습니다.   # 실패하면 이 문장이 실행자에게 간다
        check: { function: can_borrow, args: { member: $params.member } }
    permission: { roles: [사서, AI비서], actor_types: [human, agent] }
    approval:                                        # 선택: 조건에 맞으면 승인 요청으로 바뀐다
      required_if: { field: rare, op: eq, value: true }
      approver_roles: [사서]
    edits:                                           # 한 트랜잭션
      - update: target
        set: { status: 대출중 }
      - create: Loan
        values: { member_id: $params.member, book_id: $target.book_id, loaned_at: $today }
    emits: [book_lent]
```

- 속성 타입: `string` `integer` `decimal` `float` `boolean` `date` `datetime` `enum`(values 필요).
- 조건식: `{field, op, value}`. `op` 는 `eq ne in not_in gt gte lt lte is_null not_null`. 묶음은 `{all: [...]}` `{any: [...]}` `{not: {...}}`, 여러 개로 이어지는 링크는 `{some: {link, where}}` `{none: {link, where}}`, Function 은 `{function, args}`.
- `field` 에는 속성 이름이나 하나로 이어지는 링크 경로(`book.rare`)를 쓴다. 값에는 `$params.x` `$target.x` `$actor.id` `$actor.type` `$today` `$now` 를 쓸 수 있다.
- 조건식에 산술식이나 속성끼리의 비교는 쓸 수 없다. Function 으로 옮긴다.
- 편집: `update: target`, `create: <타입>`, `update_linked: <링크>`(+ `where`).
- 정책은 `security.row_policies`(역할별로 보이는 행)와 `security.property_policies`(감출 속성)에 둔다.

## Function 구현

```python
def can_borrow(ctx, member):                 # 첫 인자 ctx: ctx.objects(타입), ctx.today
    return member.loans.where({"field": "returned_at", "op": "is_null"}).count() < member.max_loans
```

테이블·컬럼 이름 대신 객체·속성·링크 이름을 쓴다. SQL 을 직접 쓰면 DB 종류에 묶이므로 피한다.

## 자주 나는 오류

| 메시지 | 원인과 해결 |
|---|---|
| 객체 타입·속성·링크가 없습니다 | 이름 오타이거나 선언 순서와 무관하게 선언 자체가 빠졌다. `describe --json` 으로 실제 이름을 확인한다 |
| 테이블·컬럼이 DB 에 없습니다 | `source.table`, 속성의 `column`, 링크의 키가 실제 스키마와 다르다 |
| 타입 불일치: DSL … ↔ DB … | 속성 타입을 DB 컬럼 타입에 맞춘다 |
| 상태 전이 … | `state_machine.transitions` 의 키가 Action 이름과 같아야 하고, 그 Action 의 `edits` 가 `to` 상태로 바꿔야 한다 |
| YAML 문법 오류 | 들여쓰기와 `{ }` 짝을 확인한다. 행·열 번호가 메시지에 있다 |
