-- ===== 조회
SELECT "t0"."loan_id" AS "loan_id",
       "t1"."title" AS "book.title"
FROM "loans" "t0"
LEFT JOIN "books" "t1" ON "t1"."book_id" = "t0"."book_id"
WHERE "t0"."member_id" = 'M001'
ORDER BY "t0"."loan_id" ASC, "t0"."loan_id" ASC
;
SELECT "t0"."member_id" AS "member_id",
       "t0"."name" AS "name",
       "t0"."phone" AS "phone",
       "t0"."grade" AS "grade",
       "t0"."max_loans" AS "max_loans",
       "t0"."joined_at" AS "joined_at"
FROM "members" "t0"
WHERE "t0"."member_id" = 'M002'
ORDER BY "t0"."member_id" ASC
LIMIT 1
;
SELECT COUNT(*) AS "n"
FROM "loans" "t0"
WHERE EXISTS (SELECT 1 FROM "members" "t1" WHERE "t1"."member_id" = "t0"."member_id" AND "t1"."member_id" = 'M002') AND "t0"."returned_at" IS NULL AND "t0"."due_date" < '2027-01-18'
;
SELECT COUNT(*) AS "n"
FROM "loans" "t0"
WHERE EXISTS (SELECT 1 FROM "members" "t1" WHERE "t1"."member_id" = "t0"."member_id" AND "t1"."member_id" = 'M002') AND "t0"."returned_at" IS NULL
;

-- ===== 판단만
SELECT "t0"."book_id" AS "book_id",
       "t0"."title" AS "title",
       "t0"."category" AS "category",
       "t0"."status" AS "status",
       "t0"."rare" AS "rare",
       "t0"."needs_repair" AS "needs_repair",
       "t0"."price" AS "price"
FROM "books" "t0"
WHERE "t0"."book_id" = 'B002'
ORDER BY "t0"."book_id" ASC
LIMIT 1
;
INSERT INTO minionto_policy_decisions
                (actor, decision, kind, object_type, target_pk, policy, detail)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
;
SELECT 1 FROM "books" WHERE "book_id" = %s
;
SELECT "t0"."status" AS "status"
FROM "books" "t0"
WHERE "t0"."book_id" = 'B002'
ORDER BY "t0"."book_id" ASC
;
SELECT "t0"."book_id" AS "book_id",
       "t0"."title" AS "title",
       "t0"."category" AS "category",
       "t0"."status" AS "status",
       "t0"."rare" AS "rare",
       "t0"."needs_repair" AS "needs_repair",
       "t0"."price" AS "price"
FROM "books" "t0"
WHERE "t0"."book_id" = 'B002' AND "t0"."needs_repair" IS NOT 1
ORDER BY "t0"."book_id" ASC
LIMIT 1
;
SELECT "t0"."member_id" AS "member_id",
       "t0"."name" AS "name",
       "t0"."phone" AS "phone",
       "t0"."grade" AS "grade",
       "t0"."max_loans" AS "max_loans",
       "t0"."joined_at" AS "joined_at"
FROM "members" "t0"
WHERE "t0"."member_id" = 'M002'
ORDER BY "t0"."member_id" ASC
LIMIT 1
;
SELECT 1 FROM "books" WHERE "book_id" = %s
;
SELECT "t0"."status" AS "status"
FROM "books" "t0"
WHERE "t0"."book_id" = 'B002'
ORDER BY "t0"."book_id" ASC
;
SELECT "t0"."book_id" AS "book_id",
       "t0"."title" AS "title",
       "t0"."category" AS "category",
       "t0"."status" AS "status",
       "t0"."rare" AS "rare",
       "t0"."needs_repair" AS "needs_repair",
       "t0"."price" AS "price"
FROM "books" "t0"
WHERE "t0"."book_id" = 'B002' AND "t0"."needs_repair" IS NOT 1
ORDER BY "t0"."book_id" ASC
LIMIT 1
;
SELECT "t0"."member_id" AS "member_id",
       "t0"."name" AS "name",
       "t0"."phone" AS "phone",
       "t0"."grade" AS "grade",
       "t0"."max_loans" AS "max_loans",
       "t0"."joined_at" AS "joined_at"
FROM "members" "t0"
WHERE "t0"."member_id" = 'M002'
ORDER BY "t0"."member_id" ASC
LIMIT 1
;
SELECT COUNT(*) AS "n"
FROM "loans" "t0"
WHERE EXISTS (SELECT 1 FROM "members" "t1" WHERE "t1"."member_id" = "t0"."member_id" AND "t1"."member_id" = 'M002') AND "t0"."returned_at" IS NULL
;

-- ===== 대출 (dry-run → 실행, 멱등 키)
SELECT "t0"."member_id" AS "member_id",
       "t0"."name" AS "name",
       "t0"."phone" AS "phone",
       "t0"."grade" AS "grade",
       "t0"."max_loans" AS "max_loans",
       "t0"."joined_at" AS "joined_at"
FROM "members" "t0"
WHERE "t0"."member_id" = 'M001'
ORDER BY "t0"."member_id" ASC
LIMIT 1
;
SELECT 1 FROM "books" WHERE "book_id" = %s
;
SELECT "t0"."status" AS "status"
FROM "books" "t0"
WHERE "t0"."book_id" = 'B002'
ORDER BY "t0"."book_id" ASC
;
SELECT "t0"."book_id" AS "book_id",
       "t0"."title" AS "title",
       "t0"."category" AS "category",
       "t0"."status" AS "status",
       "t0"."rare" AS "rare",
       "t0"."needs_repair" AS "needs_repair",
       "t0"."price" AS "price"
FROM "books" "t0"
WHERE "t0"."book_id" = 'B002' AND "t0"."needs_repair" IS NOT 1
ORDER BY "t0"."book_id" ASC
LIMIT 1
;
SELECT "t0"."member_id" AS "member_id",
       "t0"."name" AS "name",
       "t0"."phone" AS "phone",
       "t0"."grade" AS "grade",
       "t0"."max_loans" AS "max_loans",
       "t0"."joined_at" AS "joined_at"
FROM "members" "t0"
WHERE "t0"."member_id" = 'M001'
ORDER BY "t0"."member_id" ASC
LIMIT 1
;
SELECT COUNT(*) AS "n"
FROM "loans" "t0"
WHERE EXISTS (SELECT 1 FROM "members" "t1" WHERE "t1"."member_id" = "t0"."member_id" AND "t1"."member_id" = 'M001') AND "t0"."returned_at" IS NULL
;
SELECT "t0"."book_id" AS "book_id",
       "t0"."title" AS "title",
       "t0"."category" AS "category",
       "t0"."status" AS "status",
       "t0"."rare" AS "rare",
       "t0"."needs_repair" AS "needs_repair",
       "t0"."price" AS "price"
FROM "books" "t0"
WHERE "t0"."book_id" = 'B002' AND ("t0"."rare" = 1 AND 'human' = 'agent')
ORDER BY "t0"."book_id" ASC
LIMIT 1
;
SELECT "t0"."book_id" AS "book_id",
       "t0"."title" AS "title",
       "t0"."category" AS "category",
       "t0"."status" AS "status",
       "t0"."rare" AS "rare",
       "t0"."needs_repair" AS "needs_repair",
       "t0"."price" AS "price"
FROM "books" "t0"
WHERE "t0"."book_id" = 'B002'
ORDER BY "t0"."book_id" ASC
LIMIT 2
;
SELECT "book_id" AS "book_id", "status" AS "status" FROM "books" WHERE "book_id" IN (%s) ORDER BY "book_id"
;
UPDATE "books" SET "status" = %s WHERE "book_id" IN (%s)
;
SELECT "t0"."book_id" AS "book_id"
FROM "books" "t0"
WHERE "t0"."book_id" = 'B002'
ORDER BY "t0"."book_id" ASC
;
INSERT INTO "loans" ("member_id", "book_id", "loaned_at", "created_at", "loan_id") VALUES (?, ?, ?, ?, ?)
;
INSERT INTO minionto_state_transitions
                    (execution_id, action, object_type, target_pk, property, from_state, to_state, actor)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
;
INSERT INTO minionto_outbox (event_type, execution_id, object_type, target_pk, payload)
                VALUES (%s, %s, %s, %s, %s)
;
INSERT INTO minionto_action_log
                (execution_id, action, object_type, target_pk, actor, params, status, messages, changes, approval_id,
                 error)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
;
SELECT row_hash FROM minionto_action_log WHERE row_hash IS NOT NULL
                ORDER BY seq DESC LIMIT 1
;
INSERT INTO minionto_idempotency_keys (actor_id, key, request_hash, action, target_pk, execution_id)
                VALUES (%s, %s, %s, %s, %s, %s) ON CONFLICT (actor_id, key) DO NOTHING RETURNING key
;
SELECT "t0"."member_id" AS "member_id",
       "t0"."name" AS "name",
       "t0"."phone" AS "phone",
       "t0"."grade" AS "grade",
       "t0"."max_loans" AS "max_loans",
       "t0"."joined_at" AS "joined_at"
FROM "members" "t0"
WHERE "t0"."member_id" = 'M001'
ORDER BY "t0"."member_id" ASC
LIMIT 1
;
SELECT 1 FROM "books" WHERE "book_id" = %s
;
SELECT "t0"."status" AS "status"
FROM "books" "t0"
WHERE "t0"."book_id" = 'B002'
ORDER BY "t0"."book_id" ASC
;
SELECT "t0"."status" AS "status"
FROM "books" "t0"
WHERE "t0"."book_id" = 'B002'
ORDER BY "t0"."book_id" ASC
;
SELECT "t0"."book_id" AS "book_id",
       "t0"."title" AS "title",
       "t0"."category" AS "category",
       "t0"."status" AS "status",
       "t0"."rare" AS "rare",
       "t0"."needs_repair" AS "needs_repair",
       "t0"."price" AS "price"
FROM "books" "t0"
WHERE "t0"."book_id" = 'B002' AND "t0"."needs_repair" IS NOT 1
ORDER BY "t0"."book_id" ASC
LIMIT 1
;
SELECT "t0"."member_id" AS "member_id",
       "t0"."name" AS "name",
       "t0"."phone" AS "phone",
       "t0"."grade" AS "grade",
       "t0"."max_loans" AS "max_loans",
       "t0"."joined_at" AS "joined_at"
FROM "members" "t0"
WHERE "t0"."member_id" = 'M001'
ORDER BY "t0"."member_id" ASC
LIMIT 1
;
SELECT COUNT(*) AS "n"
FROM "loans" "t0"
WHERE EXISTS (SELECT 1 FROM "members" "t1" WHERE "t1"."member_id" = "t0"."member_id" AND "t1"."member_id" = 'M001') AND "t0"."returned_at" IS NULL
;
SELECT "t0"."book_id" AS "book_id",
       "t0"."title" AS "title",
       "t0"."category" AS "category",
       "t0"."status" AS "status",
       "t0"."rare" AS "rare",
       "t0"."needs_repair" AS "needs_repair",
       "t0"."price" AS "price"
FROM "books" "t0"
WHERE "t0"."book_id" = 'B002' AND ("t0"."rare" = 1 AND 'human' = 'agent')
ORDER BY "t0"."book_id" ASC
LIMIT 1
;
SELECT "t0"."book_id" AS "book_id",
       "t0"."title" AS "title",
       "t0"."category" AS "category",
       "t0"."status" AS "status",
       "t0"."rare" AS "rare",
       "t0"."needs_repair" AS "needs_repair",
       "t0"."price" AS "price"
FROM "books" "t0"
WHERE "t0"."book_id" = 'B002'
ORDER BY "t0"."book_id" ASC
LIMIT 2
;
SELECT "book_id" AS "book_id", "status" AS "status" FROM "books" WHERE "book_id" IN (%s) ORDER BY "book_id"
;
UPDATE "books" SET "status" = %s WHERE "book_id" IN (%s)
;
SELECT "t0"."book_id" AS "book_id"
FROM "books" "t0"
WHERE "t0"."book_id" = 'B002'
ORDER BY "t0"."book_id" ASC
;
INSERT INTO "loans" ("member_id", "book_id", "loaned_at", "created_at", "loan_id") VALUES (?, ?, ?, ?, ?)
;
INSERT INTO minionto_state_transitions
                    (execution_id, action, object_type, target_pk, property, from_state, to_state, actor)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
;
INSERT INTO minionto_outbox (event_type, execution_id, object_type, target_pk, payload)
                VALUES (%s, %s, %s, %s, %s)
;
INSERT INTO minionto_action_log
                (execution_id, action, object_type, target_pk, actor, params, status, messages, changes, approval_id,
                 error)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
;
SELECT row_hash FROM minionto_action_log WHERE row_hash IS NOT NULL
                ORDER BY seq DESC LIMIT 1
;
UPDATE minionto_idempotency_keys SET response = %s WHERE actor_id = %s AND key = %s
;
INSERT INTO minionto_idempotency_keys (actor_id, key, request_hash, action, target_pk, execution_id)
                VALUES (%s, %s, %s, %s, %s, %s) ON CONFLICT (actor_id, key) DO NOTHING RETURNING key
;
SELECT * FROM minionto_idempotency_keys WHERE actor_id = %s AND key = %s
;
UPDATE minionto_idempotency_keys SET replays = replays + 1, last_replayed_at = strftime('%Y-%m-%d %H:%M:%f', 'now')
                WHERE actor_id = %s AND key = %s
;

-- ===== 거부 · 권한 없음 · 잘못된 입력
SELECT "t0"."member_id" AS "member_id",
       "t0"."name" AS "name",
       "t0"."phone" AS "phone",
       "t0"."grade" AS "grade",
       "t0"."max_loans" AS "max_loans",
       "t0"."joined_at" AS "joined_at"
FROM "members" "t0"
WHERE "t0"."member_id" = 'M002'
ORDER BY "t0"."member_id" ASC
LIMIT 1
;
SELECT 1 FROM "books" WHERE "book_id" = %s
;
SELECT "t0"."status" AS "status"
FROM "books" "t0"
WHERE "t0"."book_id" = 'B003'
ORDER BY "t0"."book_id" ASC
;
SELECT "t0"."book_id" AS "book_id",
       "t0"."title" AS "title",
       "t0"."category" AS "category",
       "t0"."status" AS "status",
       "t0"."rare" AS "rare",
       "t0"."needs_repair" AS "needs_repair",
       "t0"."price" AS "price"
FROM "books" "t0"
WHERE "t0"."book_id" = 'B003' AND "t0"."needs_repair" IS NOT 1
ORDER BY "t0"."book_id" ASC
LIMIT 1
;
SELECT "t0"."member_id" AS "member_id",
       "t0"."name" AS "name",
       "t0"."phone" AS "phone",
       "t0"."grade" AS "grade",
       "t0"."max_loans" AS "max_loans",
       "t0"."joined_at" AS "joined_at"
FROM "members" "t0"
WHERE "t0"."member_id" = 'M002'
ORDER BY "t0"."member_id" ASC
LIMIT 1
;
SELECT COUNT(*) AS "n"
FROM "loans" "t0"
WHERE EXISTS (SELECT 1 FROM "members" "t1" WHERE "t1"."member_id" = "t0"."member_id" AND "t1"."member_id" = 'M002') AND "t0"."returned_at" IS NULL
;
INSERT INTO minionto_action_log
                (execution_id, action, object_type, target_pk, actor, params, status, messages, changes, approval_id,
                 error)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
;
SELECT row_hash FROM minionto_action_log WHERE row_hash IS NOT NULL
                ORDER BY seq DESC LIMIT 1
;
INSERT INTO minionto_action_log
                (execution_id, action, object_type, target_pk, actor, params, status, messages, changes, approval_id,
                 error)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
;
SELECT row_hash FROM minionto_action_log WHERE row_hash IS NOT NULL
                ORDER BY seq DESC LIMIT 1
;
SELECT "t0"."member_id" AS "member_id",
       "t0"."name" AS "name",
       "t0"."phone" AS "phone",
       "t0"."grade" AS "grade",
       "t0"."max_loans" AS "max_loans",
       "t0"."joined_at" AS "joined_at"
FROM "members" "t0"
WHERE "t0"."member_id" = 'M001'
ORDER BY "t0"."member_id" ASC
LIMIT 1
;
SELECT 1 FROM "books" WHERE "book_id" = %s
;
INSERT INTO minionto_action_log
                (execution_id, action, object_type, target_pk, actor, params, status, messages, changes, approval_id,
                 error)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
;
SELECT row_hash FROM minionto_action_log WHERE row_hash IS NOT NULL
                ORDER BY seq DESC LIMIT 1
;
SELECT 1 FROM "loans" WHERE "loan_id" = %s
;
SELECT "t0"."loan_id" AS "loan_id",
       "t0"."member_id" AS "member_id",
       "t0"."book_id" AS "book_id",
       "t0"."loaned_at" AS "loaned_at",
       "t0"."due_date" AS "due_date",
       "t0"."returned_at" AS "returned_at",
       "t0"."created_at" AS "created_at"
FROM "loans" "t0"
WHERE "t0"."loan_id" = 'L000001' AND "t0"."member_id" = 'M001'
ORDER BY "t0"."loan_id" ASC
LIMIT 1
;
INSERT INTO minionto_policy_decisions
                (actor, decision, kind, object_type, target_pk, policy, detail)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
;
INSERT INTO minionto_action_log
                (execution_id, action, object_type, target_pk, actor, params, status, messages, changes, approval_id,
                 error)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
;
SELECT row_hash FROM minionto_action_log WHERE row_hash IS NOT NULL
                ORDER BY seq DESC LIMIT 1
;

-- ===== 승인 요청 → 중복 요청 → 승인
SELECT "t0"."member_id" AS "member_id",
       "t0"."name" AS "name",
       "t0"."phone" AS "phone",
       "t0"."grade" AS "grade",
       "t0"."max_loans" AS "max_loans",
       "t0"."joined_at" AS "joined_at"
FROM "members" "t0"
WHERE "t0"."member_id" = 'M003'
ORDER BY "t0"."member_id" ASC
LIMIT 1
;
SELECT 1 FROM "books" WHERE "book_id" = %s
;
SELECT "t0"."status" AS "status"
FROM "books" "t0"
WHERE "t0"."book_id" = 'B004'
ORDER BY "t0"."book_id" ASC
;
SELECT "t0"."book_id" AS "book_id",
       "t0"."title" AS "title",
       "t0"."category" AS "category",
       "t0"."status" AS "status",
       "t0"."rare" AS "rare",
       "t0"."needs_repair" AS "needs_repair",
       "t0"."price" AS "price"
FROM "books" "t0"
WHERE "t0"."book_id" = 'B004' AND "t0"."needs_repair" IS NOT 1
ORDER BY "t0"."book_id" ASC
LIMIT 1
;
SELECT "t0"."member_id" AS "member_id",
       "t0"."name" AS "name",
       "t0"."phone" AS "phone",
       "t0"."grade" AS "grade",
       "t0"."max_loans" AS "max_loans",
       "t0"."joined_at" AS "joined_at"
FROM "members" "t0"
WHERE "t0"."member_id" = 'M003'
ORDER BY "t0"."member_id" ASC
LIMIT 1
;
SELECT COUNT(*) AS "n"
FROM "loans" "t0"
WHERE EXISTS (SELECT 1 FROM "members" "t1" WHERE "t1"."member_id" = "t0"."member_id" AND "t1"."member_id" = 'M003') AND "t0"."returned_at" IS NULL
;
SELECT "t0"."book_id" AS "book_id",
       "t0"."title" AS "title",
       "t0"."category" AS "category",
       "t0"."status" AS "status",
       "t0"."rare" AS "rare",
       "t0"."needs_repair" AS "needs_repair",
       "t0"."price" AS "price"
FROM "books" "t0"
WHERE "t0"."book_id" = 'B004' AND ("t0"."rare" = 1 AND 'agent' = 'agent')
ORDER BY "t0"."book_id" ASC
LIMIT 1
;
SELECT "t0"."book_id" AS "book_id",
       "t0"."title" AS "title",
       "t0"."category" AS "category",
       "t0"."status" AS "status",
       "t0"."rare" AS "rare",
       "t0"."needs_repair" AS "needs_repair",
       "t0"."price" AS "price"
FROM "books" "t0"
WHERE "t0"."book_id" = 'B004'
ORDER BY "t0"."book_id" ASC
LIMIT 2
;
SELECT "book_id" AS "book_id", "status" AS "status" FROM "books" WHERE "book_id" IN (%s) ORDER BY "book_id"
;
UPDATE "books" SET "status" = %s WHERE "book_id" IN (%s)
;
SELECT "t0"."book_id" AS "book_id"
FROM "books" "t0"
WHERE "t0"."book_id" = 'B004'
ORDER BY "t0"."book_id" ASC
;
INSERT INTO "loans" ("member_id", "book_id", "loaned_at", "created_at", "loan_id") VALUES (?, ?, ?, ?, ?)
;
SELECT approval_id, expires_at, requested_by FROM minionto_approval_requests
                WHERE status = 'pending' AND action = %s AND target_pk = %s AND params = %s
                  AND (expires_at IS NULL OR expires_at >= %s)
                ORDER BY created_at LIMIT 1
;
INSERT INTO minionto_approval_requests
                (approval_id, action, object_type, target_pk, requested_by, params, approver_roles, reason, status,
                 expires_at, preview)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, 'pending', %s, %s)
;
INSERT INTO minionto_outbox (event_type, execution_id, object_type, target_pk, payload)
                VALUES (%s, %s, %s, %s, %s)
;
INSERT INTO minionto_action_log
                (execution_id, action, object_type, target_pk, actor, params, status, messages, changes, approval_id,
                 error)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
;
SELECT row_hash FROM minionto_action_log WHERE row_hash IS NOT NULL
                ORDER BY seq DESC LIMIT 1
;
SELECT "t0"."member_id" AS "member_id",
       "t0"."name" AS "name",
       "t0"."phone" AS "phone",
       "t0"."grade" AS "grade",
       "t0"."max_loans" AS "max_loans",
       "t0"."joined_at" AS "joined_at"
FROM "members" "t0"
WHERE "t0"."member_id" = 'M003'
ORDER BY "t0"."member_id" ASC
LIMIT 1
;
SELECT 1 FROM "books" WHERE "book_id" = %s
;
SELECT "t0"."status" AS "status"
FROM "books" "t0"
WHERE "t0"."book_id" = 'B004'
ORDER BY "t0"."book_id" ASC
;
SELECT "t0"."book_id" AS "book_id",
       "t0"."title" AS "title",
       "t0"."category" AS "category",
       "t0"."status" AS "status",
       "t0"."rare" AS "rare",
       "t0"."needs_repair" AS "needs_repair",
       "t0"."price" AS "price"
FROM "books" "t0"
WHERE "t0"."book_id" = 'B004' AND "t0"."needs_repair" IS NOT 1
ORDER BY "t0"."book_id" ASC
LIMIT 1
;
SELECT "t0"."member_id" AS "member_id",
       "t0"."name" AS "name",
       "t0"."phone" AS "phone",
       "t0"."grade" AS "grade",
       "t0"."max_loans" AS "max_loans",
       "t0"."joined_at" AS "joined_at"
FROM "members" "t0"
WHERE "t0"."member_id" = 'M003'
ORDER BY "t0"."member_id" ASC
LIMIT 1
;
SELECT COUNT(*) AS "n"
FROM "loans" "t0"
WHERE EXISTS (SELECT 1 FROM "members" "t1" WHERE "t1"."member_id" = "t0"."member_id" AND "t1"."member_id" = 'M003') AND "t0"."returned_at" IS NULL
;
SELECT "t0"."book_id" AS "book_id",
       "t0"."title" AS "title",
       "t0"."category" AS "category",
       "t0"."status" AS "status",
       "t0"."rare" AS "rare",
       "t0"."needs_repair" AS "needs_repair",
       "t0"."price" AS "price"
FROM "books" "t0"
WHERE "t0"."book_id" = 'B004' AND ("t0"."rare" = 1 AND 'agent' = 'agent')
ORDER BY "t0"."book_id" ASC
LIMIT 1
;
SELECT "t0"."book_id" AS "book_id",
       "t0"."title" AS "title",
       "t0"."category" AS "category",
       "t0"."status" AS "status",
       "t0"."rare" AS "rare",
       "t0"."needs_repair" AS "needs_repair",
       "t0"."price" AS "price"
FROM "books" "t0"
WHERE "t0"."book_id" = 'B004'
ORDER BY "t0"."book_id" ASC
LIMIT 2
;
SELECT "book_id" AS "book_id", "status" AS "status" FROM "books" WHERE "book_id" IN (%s) ORDER BY "book_id"
;
UPDATE "books" SET "status" = %s WHERE "book_id" IN (%s)
;
SELECT "t0"."book_id" AS "book_id"
FROM "books" "t0"
WHERE "t0"."book_id" = 'B004'
ORDER BY "t0"."book_id" ASC
;
INSERT INTO "loans" ("member_id", "book_id", "loaned_at", "created_at", "loan_id") VALUES (?, ?, ?, ?, ?)
;
SELECT approval_id, expires_at, requested_by FROM minionto_approval_requests
                WHERE status = 'pending' AND action = %s AND target_pk = %s AND params = %s
                  AND (expires_at IS NULL OR expires_at >= %s)
                ORDER BY created_at LIMIT 1
;
INSERT INTO minionto_action_log
                (execution_id, action, object_type, target_pk, actor, params, status, messages, changes, approval_id,
                 error)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
;
SELECT row_hash FROM minionto_action_log WHERE row_hash IS NOT NULL
                ORDER BY seq DESC LIMIT 1
;
SELECT *, (expires_at IS NOT NULL AND expires_at < %s) AS overdue
                FROM minionto_approval_requests WHERE status = 'pending' ORDER BY created_at
;
SELECT * FROM minionto_approval_requests WHERE approval_id = %s
;
SELECT "t0"."member_id" AS "member_id",
       "t0"."name" AS "name",
       "t0"."phone" AS "phone",
       "t0"."grade" AS "grade",
       "t0"."max_loans" AS "max_loans",
       "t0"."joined_at" AS "joined_at"
FROM "members" "t0"
WHERE "t0"."member_id" = 'M003'
ORDER BY "t0"."member_id" ASC
LIMIT 1
;
SELECT 1 FROM "books" WHERE "book_id" = %s
;
SELECT "t0"."status" AS "status"
FROM "books" "t0"
WHERE "t0"."book_id" = 'B004'
ORDER BY "t0"."book_id" ASC
;
SELECT "t0"."book_id" AS "book_id",
       "t0"."title" AS "title",
       "t0"."category" AS "category",
       "t0"."status" AS "status",
       "t0"."rare" AS "rare",
       "t0"."needs_repair" AS "needs_repair",
       "t0"."price" AS "price"
FROM "books" "t0"
WHERE "t0"."book_id" = 'B004' AND "t0"."needs_repair" IS NOT 1
ORDER BY "t0"."book_id" ASC
LIMIT 1
;
SELECT "t0"."member_id" AS "member_id",
       "t0"."name" AS "name",
       "t0"."phone" AS "phone",
       "t0"."grade" AS "grade",
       "t0"."max_loans" AS "max_loans",
       "t0"."joined_at" AS "joined_at"
FROM "members" "t0"
WHERE "t0"."member_id" = 'M003'
ORDER BY "t0"."member_id" ASC
LIMIT 1
;
SELECT COUNT(*) AS "n"
FROM "loans" "t0"
WHERE EXISTS (SELECT 1 FROM "members" "t1" WHERE "t1"."member_id" = "t0"."member_id" AND "t1"."member_id" = 'M003') AND "t0"."returned_at" IS NULL
;
SELECT "t0"."book_id" AS "book_id",
       "t0"."title" AS "title",
       "t0"."category" AS "category",
       "t0"."status" AS "status",
       "t0"."rare" AS "rare",
       "t0"."needs_repair" AS "needs_repair",
       "t0"."price" AS "price"
FROM "books" "t0"
WHERE "t0"."book_id" = 'B004'
ORDER BY "t0"."book_id" ASC
LIMIT 2
;
SELECT "book_id" AS "book_id", "status" AS "status" FROM "books" WHERE "book_id" IN (%s) ORDER BY "book_id"
;
UPDATE "books" SET "status" = %s WHERE "book_id" IN (%s)
;
SELECT "t0"."book_id" AS "book_id"
FROM "books" "t0"
WHERE "t0"."book_id" = 'B004'
ORDER BY "t0"."book_id" ASC
;
INSERT INTO "loans" ("member_id", "book_id", "loaned_at", "created_at", "loan_id") VALUES (?, ?, ?, ?, ?)
;
INSERT INTO minionto_state_transitions
                    (execution_id, action, object_type, target_pk, property, from_state, to_state, actor)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
;
INSERT INTO minionto_outbox (event_type, execution_id, object_type, target_pk, payload)
                VALUES (%s, %s, %s, %s, %s)
;
INSERT INTO minionto_action_log
                (execution_id, action, object_type, target_pk, actor, params, status, messages, changes, approval_id,
                 error)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
;
SELECT row_hash FROM minionto_action_log WHERE row_hash IS NOT NULL
                ORDER BY seq DESC LIMIT 1
;
UPDATE minionto_approval_requests
                SET status = %s, decided_by = %s, decided_at = strftime('%Y-%m-%d %H:%M:%f', 'now'), comment = %s, execution_id = %s
                WHERE approval_id = %s
;
INSERT INTO minionto_outbox (event_type, execution_id, object_type, target_pk, payload)
                VALUES (%s, %s, %s, %s, %s)
;

-- ===== 승인 요청 → 반려, 만료 정리
SELECT "t0"."member_id" AS "member_id",
       "t0"."name" AS "name",
       "t0"."phone" AS "phone",
       "t0"."grade" AS "grade",
       "t0"."max_loans" AS "max_loans",
       "t0"."joined_at" AS "joined_at"
FROM "members" "t0"
WHERE "t0"."member_id" = 'M003'
ORDER BY "t0"."member_id" ASC
LIMIT 1
;
SELECT 1 FROM "books" WHERE "book_id" = %s
;
SELECT "t0"."status" AS "status"
FROM "books" "t0"
WHERE "t0"."book_id" = 'B004'
ORDER BY "t0"."book_id" ASC
;
SELECT "t0"."book_id" AS "book_id",
       "t0"."title" AS "title",
       "t0"."category" AS "category",
       "t0"."status" AS "status",
       "t0"."rare" AS "rare",
       "t0"."needs_repair" AS "needs_repair",
       "t0"."price" AS "price"
FROM "books" "t0"
WHERE "t0"."book_id" = 'B004' AND "t0"."needs_repair" IS NOT 1
ORDER BY "t0"."book_id" ASC
LIMIT 1
;
SELECT "t0"."member_id" AS "member_id",
       "t0"."name" AS "name",
       "t0"."phone" AS "phone",
       "t0"."grade" AS "grade",
       "t0"."max_loans" AS "max_loans",
       "t0"."joined_at" AS "joined_at"
FROM "members" "t0"
WHERE "t0"."member_id" = 'M003'
ORDER BY "t0"."member_id" ASC
LIMIT 1
;
SELECT COUNT(*) AS "n"
FROM "loans" "t0"
WHERE EXISTS (SELECT 1 FROM "members" "t1" WHERE "t1"."member_id" = "t0"."member_id" AND "t1"."member_id" = 'M003') AND "t0"."returned_at" IS NULL
;
INSERT INTO minionto_action_log
                (execution_id, action, object_type, target_pk, actor, params, status, messages, changes, approval_id,
                 error)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
;
SELECT row_hash FROM minionto_action_log WHERE row_hash IS NOT NULL
                ORDER BY seq DESC LIMIT 1
;
SELECT approval_id, action, object_type, target_pk, expires_at FROM minionto_approval_requests
                    WHERE status = 'pending' AND expires_at < %s ORDER BY expires_at
;

-- ===== 반납 (링크 객체 갱신) → 구독 → 발송 → 결과 기록
SELECT 1 FROM "books" WHERE "book_id" = %s
;
SELECT "t0"."status" AS "status"
FROM "books" "t0"
WHERE "t0"."book_id" = 'B002'
ORDER BY "t0"."book_id" ASC
;
SELECT "t0"."book_id" AS "book_id",
       "t0"."title" AS "title",
       "t0"."category" AS "category",
       "t0"."status" AS "status",
       "t0"."rare" AS "rare",
       "t0"."needs_repair" AS "needs_repair",
       "t0"."price" AS "price"
FROM "books" "t0"
WHERE "t0"."book_id" = 'B002'
ORDER BY "t0"."book_id" ASC
LIMIT 2
;
SELECT "book_id" AS "book_id", "status" AS "status", "needs_repair" AS "needs_repair" FROM "books" WHERE "book_id" IN (%s) ORDER BY "book_id"
;
UPDATE "books" SET "status" = %s, "needs_repair" = %s WHERE "book_id" IN (%s)
;
SELECT "t0"."loan_id" AS "loan_id",
       "t0"."member_id" AS "member_id",
       "t0"."book_id" AS "book_id",
       "t0"."loaned_at" AS "loaned_at",
       "t0"."due_date" AS "due_date",
       "t0"."returned_at" AS "returned_at",
       "t0"."created_at" AS "created_at"
FROM "loans" "t0"
WHERE EXISTS (SELECT 1 FROM "books" "t1" WHERE "t1"."book_id" = "t0"."book_id" AND "t1"."book_id" = 'B002') AND "t0"."returned_at" IS NULL
ORDER BY "t0"."loan_id" ASC
;
SELECT "loan_id" AS "loan_id", "returned_at" AS "returned_at" FROM "loans" WHERE "loan_id" IN (%s) ORDER BY "loan_id"
;
UPDATE "loans" SET "returned_at" = %s WHERE "loan_id" IN (%s)
;
INSERT INTO minionto_state_transitions
                    (execution_id, action, object_type, target_pk, property, from_state, to_state, actor)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
;
INSERT INTO minionto_outbox (event_type, execution_id, object_type, target_pk, payload)
                VALUES (%s, %s, %s, %s, %s)
;
INSERT INTO minionto_action_log
                (execution_id, action, object_type, target_pk, actor, params, status, messages, changes, approval_id,
                 error)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
;
SELECT row_hash FROM minionto_action_log WHERE row_hash IS NOT NULL
                ORDER BY seq DESC LIMIT 1
;
SELECT o.* FROM minionto_outbox o
                    WHERE o.event_type = %s AND NOT EXISTS (
                        SELECT 1 FROM minionto_event_deliveries d WHERE d.subscriber = %s AND d.event_id = o.event_id)
                    ORDER BY o.event_id LIMIT %s
;
INSERT INTO minionto_event_deliveries (subscriber, event_id, status) VALUES (%s, %s, 'skipped')
                    ON CONFLICT DO NOTHING RETURNING event_id
;
SELECT 1 FROM "books" WHERE "book_id" = %s
;
SELECT "t0"."status" AS "status"
FROM "books" "t0"
WHERE "t0"."book_id" = 'B002'
ORDER BY "t0"."book_id" ASC
;
SELECT "t0"."book_id" AS "book_id",
       "t0"."title" AS "title",
       "t0"."category" AS "category",
       "t0"."status" AS "status",
       "t0"."rare" AS "rare",
       "t0"."needs_repair" AS "needs_repair",
       "t0"."price" AS "price"
FROM "books" "t0"
WHERE "t0"."book_id" = 'B002' AND "t0"."needs_repair" IS NOT 1
ORDER BY "t0"."book_id" ASC
LIMIT 1
;
INSERT INTO minionto_idempotency_keys (actor_id, key, request_hash, action, target_pk, execution_id)
                VALUES (%s, %s, %s, %s, %s, %s) ON CONFLICT (actor_id, key) DO NOTHING RETURNING key
;
SELECT 1 FROM "books" WHERE "book_id" = %s
;
SELECT "t0"."status" AS "status"
FROM "books" "t0"
WHERE "t0"."book_id" = 'B002'
ORDER BY "t0"."book_id" ASC
;
SELECT "t0"."book_id" AS "book_id",
       "t0"."title" AS "title",
       "t0"."category" AS "category",
       "t0"."status" AS "status",
       "t0"."rare" AS "rare",
       "t0"."needs_repair" AS "needs_repair",
       "t0"."price" AS "price"
FROM "books" "t0"
WHERE "t0"."book_id" = 'B002' AND "t0"."needs_repair" IS NOT 1
ORDER BY "t0"."book_id" ASC
LIMIT 1
;
SELECT "t0"."book_id" AS "book_id",
       "t0"."title" AS "title",
       "t0"."category" AS "category",
       "t0"."status" AS "status",
       "t0"."rare" AS "rare",
       "t0"."needs_repair" AS "needs_repair",
       "t0"."price" AS "price"
FROM "books" "t0"
WHERE "t0"."book_id" = 'B002'
ORDER BY "t0"."book_id" ASC
LIMIT 2
;
SELECT "book_id" AS "book_id", "status" AS "status" FROM "books" WHERE "book_id" IN (%s) ORDER BY "book_id"
;
UPDATE "books" SET "status" = %s WHERE "book_id" IN (%s)
;
INSERT INTO minionto_state_transitions
                    (execution_id, action, object_type, target_pk, property, from_state, to_state, actor)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
;
INSERT INTO minionto_action_log
                (execution_id, action, object_type, target_pk, actor, params, status, messages, changes, approval_id,
                 error)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
;
SELECT row_hash FROM minionto_action_log WHERE row_hash IS NOT NULL
                ORDER BY seq DESC LIMIT 1
;
UPDATE minionto_idempotency_keys SET response = %s WHERE actor_id = %s AND key = %s
;
UPDATE minionto_event_deliveries SET execution_id = %s WHERE subscriber = %s AND event_id = %s
;
UPDATE minionto_event_deliveries SET status = %s, result = %s, detail = %s
                             WHERE subscriber = %s AND event_id = %s
;
SELECT o.* FROM minionto_outbox o
                    WHERE o.status = 'pending' AND o.event_type IN (%s, %s) AND o.next_attempt_at <= strftime('%Y-%m-%d %H:%M:%f', 'now')
                      AND NOT EXISTS (                       -- 같은 대상의 앞선 이벤트가 아직 끝나지 않았으면 기다린다
                          SELECT 1 FROM minionto_outbox p
                          WHERE p.object_type = o.object_type AND p.target_pk = o.target_pk
                            AND p.event_id < o.event_id AND p.status = 'pending' AND p.event_type IN (%s, %s))
                    ORDER BY o.event_id LIMIT %s
;
INSERT INTO minionto_idempotency_keys (actor_id, key, request_hash, action, target_pk, execution_id)
                VALUES (%s, %s, %s, %s, %s, %s) ON CONFLICT (actor_id, key) DO NOTHING RETURNING key
;
SELECT 1 FROM "books" WHERE "book_id" = %s
;
SELECT "t0"."book_id" AS "book_id"
FROM "books" "t0"
WHERE "t0"."book_id" = 'B002'
ORDER BY "t0"."book_id" ASC
;
INSERT INTO "notices" ("event_id", "event_type", "book_id", "channel", "attempts", "sent_at", "notice_id") VALUES (?, ?, ?, ?, ?, ?, ?)
;
INSERT INTO minionto_action_log
                (execution_id, action, object_type, target_pk, actor, params, status, messages, changes, approval_id,
                 error)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
;
SELECT row_hash FROM minionto_action_log WHERE row_hash IS NOT NULL
                ORDER BY seq DESC LIMIT 1
;
UPDATE minionto_idempotency_keys SET response = %s WHERE actor_id = %s AND key = %s
;
UPDATE minionto_outbox SET status = 'published', published_at = strftime('%Y-%m-%d %H:%M:%f', 'now'),
                attempts = %s, last_error = %s WHERE event_id = %s
;
INSERT INTO minionto_idempotency_keys (actor_id, key, request_hash, action, target_pk, execution_id)
                VALUES (%s, %s, %s, %s, %s, %s) ON CONFLICT (actor_id, key) DO NOTHING RETURNING key
;
SELECT 1 FROM "books" WHERE "book_id" = %s
;
SELECT "t0"."book_id" AS "book_id"
FROM "books" "t0"
WHERE "t0"."book_id" = 'B004'
ORDER BY "t0"."book_id" ASC
;
INSERT INTO "notices" ("event_id", "event_type", "book_id", "channel", "attempts", "sent_at", "notice_id") VALUES (?, ?, ?, ?, ?, ?, ?)
;
INSERT INTO minionto_action_log
                (execution_id, action, object_type, target_pk, actor, params, status, messages, changes, approval_id,
                 error)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
;
SELECT row_hash FROM minionto_action_log WHERE row_hash IS NOT NULL
                ORDER BY seq DESC LIMIT 1
;
UPDATE minionto_idempotency_keys SET response = %s WHERE actor_id = %s AND key = %s
;
UPDATE minionto_outbox SET status = 'published', published_at = strftime('%Y-%m-%d %H:%M:%f', 'now'),
                attempts = %s, last_error = %s WHERE event_id = %s
;
SELECT count(*) AS n FROM minionto_outbox WHERE status = 'pending' AND event_type IN (%s, %s)
;

-- ===== 이력 · 감사
SELECT t.created_at, t.property, t.from_state, t.to_state, t.action,
                       json_extract(t.actor, '$.id') AS actor_id, json_extract(t.actor, '$.type') AS actor_type, t.execution_id
                FROM minionto_state_transitions t
                WHERE t.object_type = %s AND t.target_pk = %s
                ORDER BY t.created_at, t.transition_id
;
SELECT * FROM minionto_action_log
                             WHERE (object_type = %s AND target_pk = %s) OR EXISTS (SELECT 1 FROM json_each(changes) AS c WHERE json_extract(c.value, '$.object_type') = %s AND CAST(json_extract(c.value, '$.pk') AS TEXT) = %s)
                             ORDER BY seq
;
SELECT * FROM minionto_approval_requests WHERE object_type = %s AND target_pk = %s
;
SELECT o.*, coalesce(l.created_at, o.created_at) AS at FROM minionto_outbox o
                             LEFT JOIN minionto_action_log l ON l.execution_id = o.execution_id
                             WHERE o.object_type = %s AND o.target_pk = %s
;
SELECT * FROM minionto_policy_decisions WHERE object_type = %s AND target_pk = %s
;
SELECT * FROM minionto_action_log WHERE execution_id = %s
;
SELECT object_type, target_pk, from_state, to_state
                                          FROM minionto_state_transitions WHERE execution_id = %s
                                          ORDER BY transition_id
;
SELECT event_id, event_type, status, attempts, published_at FROM minionto_outbox
                              WHERE execution_id = %s ORDER BY event_id
;
SELECT subscriber, status, result, execution_id, detail
                                          FROM minionto_event_deliveries WHERE event_id = %s
;
SELECT "t0"."notice_id" AS "notice_id",
       "t0"."event_id" AS "event_id",
       "t0"."event_type" AS "event_type",
       "t0"."book_id" AS "book_id",
       "t0"."channel" AS "channel",
       "t0"."attempts" AS "attempts",
       "t0"."sent_at" AS "sent_at"
FROM "notices" "t0"
WHERE "t0"."event_id" = 5
ORDER BY "t0"."notice_id" ASC, "t0"."notice_id" ASC
;
SELECT l.execution_id, l.action, l.changes,
                                    (SELECT count(*) FROM minionto_state_transitions t
                                     WHERE t.execution_id = l.execution_id) AS n
                             FROM minionto_action_log l WHERE l.status = 'completed'
;
SELECT o.event_id, o.event_type FROM minionto_outbox o
                             WHERE NOT (o.event_type IN (%s, %s)) AND NOT EXISTS (
                                 SELECT 1 FROM minionto_action_log l WHERE l.execution_id = o.execution_id)
;
SELECT changes FROM minionto_action_log WHERE status = 'completed' ORDER BY seq
;
SELECT "t0"."book_id" AS "book_id",
       "t0"."title" AS "title",
       "t0"."category" AS "category",
       "t0"."status" AS "status",
       "t0"."rare" AS "rare",
       "t0"."needs_repair" AS "needs_repair",
       "t0"."price" AS "price"
FROM "books" "t0"
WHERE "t0"."book_id" = 'B002'
ORDER BY "t0"."book_id" ASC
LIMIT 1
;
SELECT "t0"."loan_id" AS "loan_id",
       "t0"."member_id" AS "member_id",
       "t0"."book_id" AS "book_id",
       "t0"."loaned_at" AS "loaned_at",
       "t0"."due_date" AS "due_date",
       "t0"."returned_at" AS "returned_at",
       "t0"."created_at" AS "created_at"
FROM "loans" "t0"
WHERE "t0"."loan_id" = 'L000006'
ORDER BY "t0"."loan_id" ASC
LIMIT 1
;
SELECT "t0"."book_id" AS "book_id",
       "t0"."title" AS "title",
       "t0"."category" AS "category",
       "t0"."status" AS "status",
       "t0"."rare" AS "rare",
       "t0"."needs_repair" AS "needs_repair",
       "t0"."price" AS "price"
FROM "books" "t0"
WHERE "t0"."book_id" = 'B004'
ORDER BY "t0"."book_id" ASC
LIMIT 1
;
SELECT "t0"."loan_id" AS "loan_id",
       "t0"."member_id" AS "member_id",
       "t0"."book_id" AS "book_id",
       "t0"."loaned_at" AS "loaned_at",
       "t0"."due_date" AS "due_date",
       "t0"."returned_at" AS "returned_at",
       "t0"."created_at" AS "created_at"
FROM "loans" "t0"
WHERE "t0"."loan_id" = 'L000007'
ORDER BY "t0"."loan_id" ASC
LIMIT 1
;
SELECT "t0"."notice_id" AS "notice_id",
       "t0"."event_id" AS "event_id",
       "t0"."event_type" AS "event_type",
       "t0"."book_id" AS "book_id",
       "t0"."channel" AS "channel",
       "t0"."attempts" AS "attempts",
       "t0"."sent_at" AS "sent_at"
FROM "notices" "t0"
WHERE "t0"."notice_id" = 'N00001'
ORDER BY "t0"."notice_id" ASC
LIMIT 1
;
SELECT "t0"."notice_id" AS "notice_id",
       "t0"."event_id" AS "event_id",
       "t0"."event_type" AS "event_type",
       "t0"."book_id" AS "book_id",
       "t0"."channel" AS "channel",
       "t0"."attempts" AS "attempts",
       "t0"."sent_at" AS "sent_at"
FROM "notices" "t0"
WHERE "t0"."notice_id" = 'N00002'
ORDER BY "t0"."notice_id" ASC
LIMIT 1
;
SELECT json_extract(actor, '$.type') AS actor_type, status, count(*) AS n FROM minionto_action_log
                                   GROUP BY 1, 2 ORDER BY 1, 2
;
SELECT status, count(*) AS n,
                                        round(avg((julianday(decided_at) - julianday(created_at)) * 86400.0), 1) AS avg_sec
                                     FROM minionto_approval_requests GROUP BY 1 ORDER BY 1
;
SELECT status, count(*) AS n FROM minionto_outbox GROUP BY 1 ORDER BY 1
;
SELECT subscriber, status, result, count(*) AS n FROM minionto_event_deliveries
                                      GROUP BY 1, 2, 3 ORDER BY 1, 2, 3
;
SELECT decision, kind, count(*) AS n FROM minionto_policy_decisions
                                  GROUP BY 1, 2 ORDER BY 1, 2
;
SELECT count(*) AS keys, coalesce(sum(replays), 0) AS replays
                                       FROM minionto_idempotency_keys
;
SELECT created_at, json_extract(actor, '$.id') AS actor_id, json_extract(actor, '$.type') AS actor_type, decision, kind,
                       object_type, target_pk, policy, detail
                FROM minionto_policy_decisions ORDER BY decision_id DESC LIMIT %s
;
DELETE FROM minionto_idempotency_keys WHERE created_at < %s
