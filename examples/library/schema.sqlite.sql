-- 도서관 예제 테이블과 데이터 (SQLite)
--   sqlite3 library.db < examples/library/schema.sqlite.sql      (sqlite3 명령이 없으면 README 의 python 한 줄)
--   export LIBRARY_DATABASE_URL=sqlite:///library.db
--
-- SQLite 에는 날짜·시각·boolean 타입이 없다. 날짜는 'YYYY-MM-DD', 시각은 'YYYY-MM-DD HH:MM:SS' 문자열로,
-- boolean 은 1/0 으로 저장한다. 엔진이 온톨로지의 속성 타입을 보고 date · datetime · bool 로 바꿔 돌려준다.
-- 선언 타입(date · timestamp · boolean)은 SQLite 에게는 의미가 없지만 `minionto validate --db` 가 읽는다.

CREATE TABLE members (
    member_id text PRIMARY KEY,
    name      text NOT NULL,
    phone     text,
    grade     text NOT NULL CHECK (grade IN ('일반', '우수', '명예')),
    max_loans integer NOT NULL,
    joined_at date NOT NULL
);

CREATE TABLE books (
    book_id      text PRIMARY KEY,
    title        text NOT NULL,
    category     text NOT NULL CHECK (category IN ('기술', '인문', '과학')),
    status       text NOT NULL CHECK (status IN ('대출가능', '대출중', '정리중', '폐기')),
    rare         boolean NOT NULL DEFAULT false,
    needs_repair boolean,
    price        numeric(10, 2) NOT NULL
);

CREATE TABLE loans (
    loan_id     text PRIMARY KEY,
    member_id   text NOT NULL REFERENCES members,
    book_id     text NOT NULL REFERENCES books,
    loaned_at   date NOT NULL,
    due_date    date,
    returned_at date,
    created_at  timestamp NOT NULL
);

CREATE TABLE tags (
    tag_id text PRIMARY KEY,
    name   text NOT NULL
);

CREATE TABLE book_tags (
    book_id text NOT NULL REFERENCES books,
    tag_id  text NOT NULL REFERENCES tags,
    PRIMARY KEY (book_id, tag_id)
);

CREATE TABLE notices (
    notice_id  text PRIMARY KEY,
    event_id   bigint NOT NULL,
    event_type text NOT NULL,
    book_id    text NOT NULL REFERENCES books,
    channel    text NOT NULL CHECK (channel IN ('문자', '메일')),
    attempts   integer NOT NULL,
    sent_at    timestamp NOT NULL
);

INSERT INTO members VALUES
    ('M001', '김하늘', '010-1111-0001', '우수', 2, '2025-03-02'),
    ('M002', '이바다', '010-1111-0002', '일반', 1, '2026-06-15'),
    ('M003', '박나무', NULL,            '명예', 5, '2020-01-10'),
    ('M004', '최구름', '010-1111-0004', '일반', 2, '2026-11-30');

INSERT INTO books VALUES
    ('B001', '온톨로지 입문',     '기술', '대출중',   false, NULL,  28000.00),
    ('B002', 'PostgreSQL 실전',   '기술', '대출가능', false, false, 35000.00),
    ('B003', '에이전트 설계',     '기술', '대출가능', false, NULL,  32000.00),
    ('B004', '조선 고지도 영인본', '인문', '대출가능', true,  false, 450000.00),
    ('B005', '별의 일생',         '과학', '대출중',   false, false, 19500.50),
    ('B006', '논리학 산책',       '인문', '정리중',   false, true,  17000.00),
    ('B007', '낡은 사전',         '인문', '폐기',     false, true,  9000.00),
    ('B008', '세포 이야기',       '과학', '정리중',   false, false, 21000.00);

INSERT INTO loans VALUES
    ('L000001', 'M002', 'B001', '2027-01-05', '2027-01-12', NULL,              '2027-01-05 10:00:00'),
    ('L000002', 'M001', 'B005', '2027-01-10', '2027-01-24', NULL,              '2027-01-10 14:30:00'),
    ('L000003', 'M001', 'B002', '2026-12-01', '2026-12-15', '2026-12-10', '2026-12-01 09:00:00'),
    ('L000004', 'M003', 'B006', '2026-12-20', '2027-01-03', '2027-01-17', '2026-12-20 16:20:00'),
    ('L000005', 'M004', 'B008', '2027-01-02', NULL,              '2027-01-16', '2027-01-02 11:45:00');

INSERT INTO tags VALUES ('T01', '데이터'), ('T02', 'AI'), ('T03', '역사'), ('T04', '입문');

INSERT INTO book_tags VALUES
    ('B001', 'T01'), ('B001', 'T04'),
    ('B002', 'T01'),
    ('B003', 'T02'),
    ('B004', 'T03'),
    ('B006', 'T04');
