-- eq
SELECT "t0"."book_id" AS "book_id",
       "t0"."title" AS "title",
       "t0"."category" AS "category",
       "t0"."status" AS "status",
       "t0"."rare" AS "rare",
       "t0"."needs_repair" AS "needs_repair",
       "t0"."price" AS "price"
FROM "books" "t0"
WHERE "t0"."status" = '대출가능'
ORDER BY "t0"."book_id" ASC

-- in_list
SELECT "t0"."book_id" AS "book_id",
       "t0"."title" AS "title",
       "t0"."category" AS "category",
       "t0"."status" AS "status",
       "t0"."rare" AS "rare",
       "t0"."needs_repair" AS "needs_repair",
       "t0"."price" AS "price"
FROM "books" "t0"
WHERE "t0"."status" IN ('대출중', '정리중')
ORDER BY "t0"."book_id" ASC, "t0"."book_id" ASC

-- not_in
SELECT "t0"."book_id" AS "book_id",
       "t0"."title" AS "title",
       "t0"."category" AS "category",
       "t0"."status" AS "status",
       "t0"."rare" AS "rare",
       "t0"."needs_repair" AS "needs_repair",
       "t0"."price" AS "price"
FROM "books" "t0"
WHERE NOT COALESCE("t0"."status" IN ('폐기'), FALSE)
ORDER BY "t0"."book_id" ASC

-- empty_in
SELECT "t0"."book_id" AS "book_id",
       "t0"."title" AS "title",
       "t0"."category" AS "category",
       "t0"."status" AS "status",
       "t0"."rare" AS "rare",
       "t0"."needs_repair" AS "needs_repair",
       "t0"."price" AS "price"
FROM "books" "t0"
WHERE FALSE
ORDER BY "t0"."book_id" ASC

-- null_safe_ne
SELECT "t0"."book_id" AS "book_id",
       "t0"."title" AS "title",
       "t0"."category" AS "category",
       "t0"."status" AS "status",
       "t0"."rare" AS "rare",
       "t0"."needs_repair" AS "needs_repair",
       "t0"."price" AS "price"
FROM "books" "t0"
WHERE "t0"."needs_repair" IS DISTINCT FROM true
ORDER BY "t0"."book_id" ASC

-- is_null_not_null
SELECT "t0"."loan_id" AS "loan_id",
       "t0"."member_id" AS "member_id",
       "t0"."book_id" AS "book_id",
       "t0"."loaned_at" AS "loaned_at",
       "t0"."due_date" AS "due_date",
       "t0"."returned_at" AS "returned_at",
       "t0"."created_at" AS "created_at"
FROM "loans" "t0"
WHERE "t0"."returned_at" IS NULL AND "t0"."due_date" IS NOT NULL
ORDER BY "t0"."loan_id" ASC

-- logic
SELECT "t0"."book_id" AS "book_id",
       "t0"."title" AS "title",
       "t0"."category" AS "category",
       "t0"."status" AS "status",
       "t0"."rare" AS "rare",
       "t0"."needs_repair" AS "needs_repair",
       "t0"."price" AS "price"
FROM "books" "t0"
WHERE ("t0"."price" >= 100000 OR ("t0"."category" = '과학' AND "t0"."price" < 20000) OR NOT COALESCE("t0"."rare" = false, FALSE))
ORDER BY "t0"."book_id" ASC

-- today
SELECT "t0"."loan_id" AS "loan_id",
       "t0"."member_id" AS "member_id",
       "t0"."book_id" AS "book_id",
       "t0"."loaned_at" AS "loaned_at",
       "t0"."due_date" AS "due_date",
       "t0"."returned_at" AS "returned_at",
       "t0"."created_at" AS "created_at"
FROM "loans" "t0"
WHERE "t0"."due_date" < '2027-01-18'::date
ORDER BY "t0"."loan_id" ASC

-- date_range
SELECT "t0"."loan_id" AS "loan_id",
       "t0"."member_id" AS "member_id",
       "t0"."book_id" AS "book_id",
       "t0"."loaned_at" AS "loaned_at",
       "t0"."due_date" AS "due_date",
       "t0"."returned_at" AS "returned_at",
       "t0"."created_at" AS "created_at"
FROM "loans" "t0"
WHERE "t0"."loaned_at" >= '2027-01-01'::date AND "t0"."loaned_at" <= '2027-01-31'::date
ORDER BY "t0"."loan_id" ASC

-- path_join
SELECT "t0"."loan_id" AS "loan_id",
       "t0"."member_id" AS "member_id",
       "t0"."book_id" AS "book_id",
       "t0"."loaned_at" AS "loaned_at",
       "t0"."due_date" AS "due_date",
       "t0"."returned_at" AS "returned_at",
       "t0"."created_at" AS "created_at"
FROM "loans" "t0"
LEFT JOIN "books" "t1" ON "t1"."book_id" = "t0"."book_id"
LEFT JOIN "members" "t2" ON "t2"."member_id" = "t0"."member_id"
WHERE "t1"."category" = '기술' AND "t2"."grade" IN ('우수', '명예')
ORDER BY "t1"."title" ASC, "t0"."loan_id" DESC NULLS LAST, "t0"."loan_id" ASC

-- some
SELECT "t0"."member_id" AS "member_id",
       "t0"."name" AS "name",
       "t0"."phone" AS "phone",
       "t0"."grade" AS "grade",
       "t0"."max_loans" AS "max_loans",
       "t0"."joined_at" AS "joined_at"
FROM "members" "t0"
WHERE EXISTS (SELECT 1 FROM "loans" "t1" WHERE "t1"."member_id" = "t0"."member_id" AND "t1"."returned_at" IS NULL)
ORDER BY "t0"."member_id" ASC

-- none
SELECT "t0"."member_id" AS "member_id",
       "t0"."name" AS "name",
       "t0"."phone" AS "phone",
       "t0"."grade" AS "grade",
       "t0"."max_loans" AS "max_loans",
       "t0"."joined_at" AS "joined_at"
FROM "members" "t0"
WHERE NOT EXISTS (SELECT 1 FROM "loans" "t1" WHERE "t1"."member_id" = "t0"."member_id" AND "t1"."returned_at" IS NULL)
ORDER BY "t0"."member_id" ASC

-- nested_some
SELECT "t0"."member_id" AS "member_id",
       "t0"."name" AS "name",
       "t0"."phone" AS "phone",
       "t0"."grade" AS "grade",
       "t0"."max_loans" AS "max_loans",
       "t0"."joined_at" AS "joined_at"
FROM "members" "t0"
WHERE EXISTS (SELECT 1 FROM "loans" "t1" LEFT JOIN "books" "t2" ON "t2"."book_id" = "t1"."book_id" WHERE "t1"."member_id" = "t0"."member_id" AND ("t2"."rare" = true AND "t1"."returned_at" IS NULL))
ORDER BY "t0"."member_id" ASC

-- many_to_many
SELECT "t0"."book_id" AS "book_id",
       "t0"."title" AS "title",
       "t0"."category" AS "category",
       "t0"."status" AS "status",
       "t0"."rare" AS "rare",
       "t0"."needs_repair" AS "needs_repair",
       "t0"."price" AS "price"
FROM "books" "t0"
WHERE EXISTS (SELECT 1 FROM "book_tags" "t2" JOIN "tags" "t1" ON "t1"."tag_id" = "t2"."tag_id" WHERE "t2"."book_id" = "t0"."book_id" AND "t1"."name" = '데이터')
ORDER BY "t0"."book_id" ASC

-- pivot_many
SELECT "t0"."loan_id" AS "loan_id",
       "t0"."member_id" AS "member_id",
       "t0"."book_id" AS "book_id",
       "t0"."loaned_at" AS "loaned_at",
       "t0"."due_date" AS "due_date",
       "t0"."returned_at" AS "returned_at",
       "t0"."created_at" AS "created_at"
FROM "loans" "t0"
WHERE EXISTS (SELECT 1 FROM "members" "t1" WHERE "t1"."member_id" = "t0"."member_id" AND "t1"."member_id" = 'M001')
ORDER BY "t0"."loan_id" ASC

-- pivot_chain
SELECT "t0"."book_id" AS "book_id",
       "t0"."title" AS "title",
       "t0"."category" AS "category",
       "t0"."status" AS "status",
       "t0"."rare" AS "rare",
       "t0"."needs_repair" AS "needs_repair",
       "t0"."price" AS "price"
FROM "books" "t0"
WHERE EXISTS (SELECT 1 FROM "loans" "t1" WHERE "t1"."book_id" = "t0"."book_id" AND EXISTS (SELECT 1 FROM "members" "t2" WHERE "t2"."member_id" = "t1"."member_id" AND "t2"."grade" = '우수'))
ORDER BY "t0"."book_id" ASC, "t0"."book_id" ASC

-- pivot_through
SELECT "t0"."book_id" AS "book_id",
       "t0"."title" AS "title",
       "t0"."category" AS "category",
       "t0"."status" AS "status",
       "t0"."rare" AS "rare",
       "t0"."needs_repair" AS "needs_repair",
       "t0"."price" AS "price"
FROM "books" "t0"
WHERE EXISTS (SELECT 1 FROM "book_tags" "t2" JOIN "tags" "t1" ON "t1"."tag_id" = "t2"."tag_id" WHERE "t2"."book_id" = "t0"."book_id" AND "t1"."name" = '입문') AND "t0"."status" = '대출가능'
ORDER BY "t0"."book_id" ASC

-- pivot_through_back
SELECT "t0"."tag_id" AS "tag_id",
       "t0"."name" AS "name"
FROM "tags" "t0"
WHERE EXISTS (SELECT 1 FROM "book_tags" "t2" JOIN "books" "t1" ON "t1"."book_id" = "t2"."book_id" WHERE "t2"."tag_id" = "t0"."tag_id" AND "t1"."category" = '기술')
ORDER BY "t0"."tag_id" ASC, "t0"."tag_id" ASC

-- enum_order
SELECT "t0"."member_id" AS "member_id",
       "t0"."name" AS "name",
       "t0"."phone" AS "phone",
       "t0"."grade" AS "grade",
       "t0"."max_loans" AS "max_loans",
       "t0"."joined_at" AS "joined_at"
FROM "members" "t0"
ORDER BY array_position(ARRAY['일반', '우수', '명예']::text[], "t0"."grade"::text) ASC, "t0"."member_id" DESC NULLS LAST, "t0"."member_id" ASC

-- enum_order_path
SELECT "t0"."loan_id" AS "loan_id",
       "t0"."member_id" AS "member_id",
       "t0"."book_id" AS "book_id",
       "t0"."loaned_at" AS "loaned_at",
       "t0"."due_date" AS "due_date",
       "t0"."returned_at" AS "returned_at",
       "t0"."created_at" AS "created_at"
FROM "loans" "t0"
LEFT JOIN "members" "t1" ON "t1"."member_id" = "t0"."member_id"
ORDER BY array_position(ARRAY['일반', '우수', '명예']::text[], "t1"."grade"::text) DESC NULLS LAST, "t0"."loan_id" ASC, "t0"."loan_id" ASC
LIMIT 2

-- page
SELECT "t0"."book_id" AS "book_id",
       "t0"."title" AS "title",
       "t0"."category" AS "category",
       "t0"."status" AS "status",
       "t0"."rare" AS "rare",
       "t0"."needs_repair" AS "needs_repair",
       "t0"."price" AS "price"
FROM "books" "t0"
ORDER BY "t0"."price" DESC NULLS LAST, "t0"."book_id" ASC
LIMIT 2
OFFSET 4

-- quoting
SELECT "t0"."book_id" AS "book_id",
       "t0"."title" AS "title",
       "t0"."category" AS "category",
       "t0"."status" AS "status",
       "t0"."rare" AS "rare",
       "t0"."needs_repair" AS "needs_repair",
       "t0"."price" AS "price"
FROM "books" "t0"
WHERE "t0"."title" = 'x'' OR ''1''=''1'
ORDER BY "t0"."book_id" ASC

-- decimal_bool
SELECT "t0"."book_id" AS "book_id",
       "t0"."title" AS "title",
       "t0"."category" AS "category",
       "t0"."status" AS "status",
       "t0"."rare" AS "rare",
       "t0"."needs_repair" AS "needs_repair",
       "t0"."price" AS "price"
FROM "books" "t0"
WHERE "t0"."price" > 19500.50 AND "t0"."rare" = true
ORDER BY "t0"."book_id" ASC

-- params
SELECT "t0"."loan_id" AS "loan_id",
       "t0"."member_id" AS "member_id",
       "t0"."book_id" AS "book_id",
       "t0"."loaned_at" AS "loaned_at",
       "t0"."due_date" AS "due_date",
       "t0"."returned_at" AS "returned_at",
       "t0"."created_at" AS "created_at"
FROM "loans" "t0"
WHERE "t0"."member_id" = 'M001'
ORDER BY "t0"."loan_id" ASC

-- actor
SELECT "t0"."loan_id" AS "loan_id",
       "t0"."member_id" AS "member_id",
       "t0"."book_id" AS "book_id",
       "t0"."loaned_at" AS "loaned_at",
       "t0"."due_date" AS "due_date",
       "t0"."returned_at" AS "returned_at",
       "t0"."created_at" AS "created_at"
FROM "loans" "t0"
WHERE "t0"."member_id" = 'M001'
ORDER BY "t0"."loan_id" ASC

-- row_policy
SELECT "t0"."loan_id" AS "loan_id",
       "t0"."member_id" AS "member_id",
       "t0"."book_id" AS "book_id",
       "t0"."loaned_at" AS "loaned_at",
       "t0"."due_date" AS "due_date",
       "t0"."returned_at" AS "returned_at",
       "t0"."created_at" AS "created_at"
FROM "loans" "t0"
WHERE "t0"."member_id" = 'M001'
ORDER BY "t0"."loan_id" ASC, "t0"."loan_id" ASC

-- row_policy_pivot
SELECT "t0"."member_id" AS "member_id",
       "t0"."name" AS "name",
       "t0"."phone" AS "phone",
       "t0"."grade" AS "grade",
       "t0"."max_loans" AS "max_loans",
       "t0"."joined_at" AS "joined_at"
FROM "members" "t0"
WHERE EXISTS (SELECT 1 FROM "loans" "t1" WHERE "t1"."member_id" = "t0"."member_id" AND (EXISTS (SELECT 1 FROM "books" "t2" WHERE "t2"."book_id" = "t1"."book_id" AND "t2"."book_id" = 'B005') AND "t1"."member_id" = 'M001')) AND "t0"."member_id" = 'M001'
ORDER BY "t0"."member_id" ASC

-- property_policy
SELECT "t0"."member_id" AS "member_id",
       "t0"."name" AS "name",
       "t0"."grade" AS "grade",
       "t0"."max_loans" AS "max_loans",
       "t0"."joined_at" AS "joined_at"
FROM "members" "t0"
ORDER BY "t0"."member_id" ASC, "t0"."member_id" ASC

-- candidates
SELECT "t0"."book_id" AS "book_id",
       "t0"."title" AS "title",
       "t0"."category" AS "category",
       "t0"."status" AS "status",
       "t0"."rare" AS "rare",
       "t0"."needs_repair" AS "needs_repair",
       "t0"."price" AS "price"
FROM "books" "t0"
WHERE "t0"."status" IN ('대출가능') AND "t0"."needs_repair" IS DISTINCT FROM true
ORDER BY "t0"."book_id" ASC

-- candidates_no_actor
SELECT "t0"."book_id" AS "book_id",
       "t0"."title" AS "title",
       "t0"."category" AS "category",
       "t0"."status" AS "status",
       "t0"."rare" AS "rare",
       "t0"."needs_repair" AS "needs_repair",
       "t0"."price" AS "price"
FROM "books" "t0"
WHERE "t0"."status" IN ('대출가능', '정리중') AND "t0"."rare" = false
ORDER BY "t0"."book_id" ASC

-- candidates_member
SELECT "t0"."loan_id" AS "loan_id",
       "t0"."member_id" AS "member_id",
       "t0"."book_id" AS "book_id",
       "t0"."loaned_at" AS "loaned_at",
       "t0"."due_date" AS "due_date",
       "t0"."returned_at" AS "returned_at",
       "t0"."created_at" AS "created_at"
FROM "loans" "t0"
LEFT JOIN "books" "t1" ON "t1"."book_id" = "t0"."book_id"
WHERE "t0"."returned_at" IS NULL AND "t1"."rare" = false AND "t0"."member_id" = 'M001'
ORDER BY "t0"."loan_id" ASC

-- rows
SELECT "t0"."loan_id" AS "loan_id",
       "t1"."name" AS "member.name",
       "t2"."title" AS "book.title"
FROM "loans" "t0"
LEFT JOIN "members" "t1" ON "t1"."member_id" = "t0"."member_id"
LEFT JOIN "books" "t2" ON "t2"."book_id" = "t0"."book_id"
WHERE "t0"."returned_at" IS NULL
ORDER BY "t0"."loan_id" ASC, "t0"."loan_id" ASC

-- count
SELECT COUNT(*) AS "n"
FROM "loans" "t0"
WHERE "t0"."returned_at" IS NULL

-- count_by
SELECT "t1"."grade" AS "member.grade",
       COUNT(*) AS "count"
FROM "loans" "t0"
LEFT JOIN "members" "t1" ON "t1"."member_id" = "t0"."member_id"
GROUP BY "t1"."grade"

-- aggregate
SELECT SUM("t0"."price") AS "total",
       MAX("t0"."price") AS "top",
       MIN("t0"."price") AS "low",
       AVG("t0"."price") AS "mean",
       COUNT(*) AS "n"
FROM "books" "t0"
WHERE "t0"."category" = '과학'
