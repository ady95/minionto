-- 도서관 예제 테이블과 데이터
--   createdb library && psql library -f examples/library/schema.sql

CREATE TABLE members (
    member_id text PRIMARY KEY,
    name      text NOT NULL,
    max_loans integer NOT NULL
);

CREATE TABLE books (
    book_id text PRIMARY KEY,
    title   text NOT NULL,
    status  text NOT NULL CHECK (status IN ('대출가능', '대출중'))
);

CREATE TABLE loans (
    loan_id     text PRIMARY KEY,
    member_id   text NOT NULL REFERENCES members,
    book_id     text NOT NULL REFERENCES books,
    loaned_at   date NOT NULL,
    returned_at date
);

INSERT INTO members VALUES ('M001', '김하늘', 2), ('M002', '이바다', 1);
INSERT INTO books VALUES
    ('B001', '온톨로지 입문', '대출중'),
    ('B002', 'PostgreSQL 실전', '대출가능'),
    ('B003', '에이전트 설계', '대출가능');
INSERT INTO loans VALUES ('L000001', 'M002', 'B001', DATE '2027-01-10', NULL);
