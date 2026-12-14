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
WHERE EXISTS (SELECT 1 FROM "members" "t1" WHERE "t1"."member_id" = "t0"."member_id" AND "t1"."member_id" = 'M002') AND "t0"."returned_at" IS NULL AND "t0"."due_date" < '2027-01-18'::date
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
INSERT INTO minionto.policy_decisions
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
WHERE "t0"."book_id" = 'B002' AND "t0"."needs_repair" IS DISTINCT FROM true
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
WHERE "t0"."book_id" = 'B002' AND "t0"."needs_repair" IS DISTINCT FROM true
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
SELECT set_config('lock_timeout', %s, true)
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
SELECT 1 FROM "books" WHERE "book_id" = %s FOR UPDATE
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
WHERE "t0"."book_id" = 'B002' AND "t0"."needs_repair" IS DISTINCT FROM true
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
WHERE "t0"."book_id" = 'B002' AND ("t0"."rare" = true AND 'human' = 'agent')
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
SELECT "book_id" AS "book_id", "status" AS "status" FROM "books" WHERE "book_id" = ANY(%s) ORDER BY "book_id" FOR UPDATE
;
UPDATE "books" SET "status" = %s WHERE "book_id" = ANY(%s)
;
SELECT "t0"."book_id" AS "book_id"
FROM "books" "t0"
WHERE "t0"."book_id" = 'B002'
ORDER BY "t0"."book_id" ASC
;
SELECT pg_advisory_xact_lock(hashtext(%s))
;
SELECT max("loan_id") AS m FROM "loans" WHERE "loan_id" ~ %s
;
INSERT INTO "loans" ("member_id", "book_id", "loaned_at", "created_at", "loan_id") VALUES (%s, %s, %s, %s, %s)
;
INSERT INTO minionto.state_transitions
                    (execution_id, action, object_type, target_pk, property, from_state, to_state, actor)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
;
INSERT INTO minionto.outbox (event_type, execution_id, object_type, target_pk, payload)
                VALUES (%s, %s, %s, %s, %s)
;
INSERT INTO minionto.action_log
                (execution_id, action, object_type, target_pk, actor, params, status, messages, changes, approval_id,
                 error)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
;
SELECT pg_advisory_xact_lock(hashtext(%s))
;
SELECT row_hash FROM minionto.action_log WHERE row_hash IS NOT NULL
                ORDER BY seq DESC LIMIT 1
;
UPDATE minionto.action_log l SET prev_hash = %s, row_hash = minionto.log_digest(%s, l)
                WHERE execution_id = %s
;
SELECT set_config('lock_timeout', %s, true)
;
INSERT INTO minionto.idempotency_keys (actor_id, key, request_hash, action, target_pk, execution_id)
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
SELECT 1 FROM "books" WHERE "book_id" = %s FOR UPDATE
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
WHERE "t0"."book_id" = 'B002' AND "t0"."needs_repair" IS DISTINCT FROM true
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
WHERE "t0"."book_id" = 'B002' AND ("t0"."rare" = true AND 'human' = 'agent')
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
SELECT "book_id" AS "book_id", "status" AS "status" FROM "books" WHERE "book_id" = ANY(%s) ORDER BY "book_id" FOR UPDATE
;
UPDATE "books" SET "status" = %s WHERE "book_id" = ANY(%s)
;
SELECT "t0"."book_id" AS "book_id"
FROM "books" "t0"
WHERE "t0"."book_id" = 'B002'
ORDER BY "t0"."book_id" ASC
;
SELECT pg_advisory_xact_lock(hashtext(%s))
;
SELECT max("loan_id") AS m FROM "loans" WHERE "loan_id" ~ %s
;
INSERT INTO "loans" ("member_id", "book_id", "loaned_at", "created_at", "loan_id") VALUES (%s, %s, %s, %s, %s)
;
INSERT INTO minionto.state_transitions
                    (execution_id, action, object_type, target_pk, property, from_state, to_state, actor)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
;
INSERT INTO minionto.outbox (event_type, execution_id, object_type, target_pk, payload)
                VALUES (%s, %s, %s, %s, %s)
;
INSERT INTO minionto.action_log
                (execution_id, action, object_type, target_pk, actor, params, status, messages, changes, approval_id,
                 error)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
;
SELECT pg_advisory_xact_lock(hashtext(%s))
;
SELECT row_hash FROM minionto.action_log WHERE row_hash IS NOT NULL
                ORDER BY seq DESC LIMIT 1
;
UPDATE minionto.action_log l SET prev_hash = %s, row_hash = minionto.log_digest(%s, l)
                WHERE execution_id = %s
;
UPDATE minionto.idempotency_keys SET response = %s WHERE actor_id = %s AND key = %s
;
SELECT set_config('lock_timeout', %s, true)
;
INSERT INTO minionto.idempotency_keys (actor_id, key, request_hash, action, target_pk, execution_id)
                VALUES (%s, %s, %s, %s, %s, %s) ON CONFLICT (actor_id, key) DO NOTHING RETURNING key
;
SELECT * FROM minionto.idempotency_keys WHERE actor_id = %s AND key = %s FOR UPDATE
;
UPDATE minionto.idempotency_keys SET replays = replays + 1, last_replayed_at = clock_timestamp()
                WHERE actor_id = %s AND key = %s
;

-- ===== 거부 · 권한 없음 · 잘못된 입력
SELECT set_config('lock_timeout', %s, true)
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
SELECT 1 FROM "books" WHERE "book_id" = %s FOR UPDATE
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
WHERE "t0"."book_id" = 'B003' AND "t0"."needs_repair" IS DISTINCT FROM true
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
INSERT INTO minionto.action_log
                (execution_id, action, object_type, target_pk, actor, params, status, messages, changes, approval_id,
                 error)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
;
SELECT pg_advisory_xact_lock(hashtext(%s))
;
SELECT row_hash FROM minionto.action_log WHERE row_hash IS NOT NULL
                ORDER BY seq DESC LIMIT 1
;
UPDATE minionto.action_log l SET prev_hash = %s, row_hash = minionto.log_digest(%s, l)
                WHERE execution_id = %s
;
SELECT set_config('lock_timeout', %s, true)
;
INSERT INTO minionto.action_log
                (execution_id, action, object_type, target_pk, actor, params, status, messages, changes, approval_id,
                 error)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
;
SELECT pg_advisory_xact_lock(hashtext(%s))
;
SELECT row_hash FROM minionto.action_log WHERE row_hash IS NOT NULL
                ORDER BY seq DESC LIMIT 1
;
UPDATE minionto.action_log l SET prev_hash = %s, row_hash = minionto.log_digest(%s, l)
                WHERE execution_id = %s
;
SELECT set_config('lock_timeout', %s, true)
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
SELECT 1 FROM "books" WHERE "book_id" = %s FOR UPDATE
;
INSERT INTO minionto.action_log
                (execution_id, action, object_type, target_pk, actor, params, status, messages, changes, approval_id,
                 error)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
;
SELECT pg_advisory_xact_lock(hashtext(%s))
;
SELECT row_hash FROM minionto.action_log WHERE row_hash IS NOT NULL
                ORDER BY seq DESC LIMIT 1
;
UPDATE minionto.action_log l SET prev_hash = %s, row_hash = minionto.log_digest(%s, l)
                WHERE execution_id = %s
;
SELECT set_config('lock_timeout', %s, true)
;
SELECT 1 FROM "loans" WHERE "loan_id" = %s FOR UPDATE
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
INSERT INTO minionto.policy_decisions
                (actor, decision, kind, object_type, target_pk, policy, detail)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
;
INSERT INTO minionto.action_log
                (execution_id, action, object_type, target_pk, actor, params, status, messages, changes, approval_id,
                 error)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
;
SELECT pg_advisory_xact_lock(hashtext(%s))
;
SELECT row_hash FROM minionto.action_log WHERE row_hash IS NOT NULL
                ORDER BY seq DESC LIMIT 1
;
UPDATE minionto.action_log l SET prev_hash = %s, row_hash = minionto.log_digest(%s, l)
                WHERE execution_id = %s
;

-- ===== 승인 요청 → 중복 요청 → 승인
SELECT set_config('lock_timeout', %s, true)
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
SELECT 1 FROM "books" WHERE "book_id" = %s FOR UPDATE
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
WHERE "t0"."book_id" = 'B004' AND "t0"."needs_repair" IS DISTINCT FROM true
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
WHERE "t0"."book_id" = 'B004' AND ("t0"."rare" = true AND 'agent' = 'agent')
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
SELECT "book_id" AS "book_id", "status" AS "status" FROM "books" WHERE "book_id" = ANY(%s) ORDER BY "book_id" FOR UPDATE
;
UPDATE "books" SET "status" = %s WHERE "book_id" = ANY(%s)
;
SELECT "t0"."book_id" AS "book_id"
FROM "books" "t0"
WHERE "t0"."book_id" = 'B004'
ORDER BY "t0"."book_id" ASC
;
SELECT pg_advisory_xact_lock(hashtext(%s))
;
SELECT max("loan_id") AS m FROM "loans" WHERE "loan_id" ~ %s
;
INSERT INTO "loans" ("member_id", "book_id", "loaned_at", "created_at", "loan_id") VALUES (%s, %s, %s, %s, %s)
;
SELECT approval_id, expires_at, requested_by FROM minionto.approval_requests
                WHERE status = 'pending' AND action = %s AND target_pk = %s AND params = %s
                  AND (expires_at IS NULL OR expires_at >= %s)
                ORDER BY created_at LIMIT 1
;
INSERT INTO minionto.approval_requests
                (approval_id, action, object_type, target_pk, requested_by, params, approver_roles, reason, status,
                 expires_at, preview)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, 'pending', %s, %s)
;
INSERT INTO minionto.outbox (event_type, execution_id, object_type, target_pk, payload)
                VALUES (%s, %s, %s, %s, %s)
;
INSERT INTO minionto.action_log
                (execution_id, action, object_type, target_pk, actor, params, status, messages, changes, approval_id,
                 error)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
;
SELECT pg_advisory_xact_lock(hashtext(%s))
;
SELECT row_hash FROM minionto.action_log WHERE row_hash IS NOT NULL
                ORDER BY seq DESC LIMIT 1
;
UPDATE minionto.action_log l SET prev_hash = %s, row_hash = minionto.log_digest(%s, l)
                WHERE execution_id = %s
;
SELECT set_config('lock_timeout', %s, true)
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
SELECT 1 FROM "books" WHERE "book_id" = %s FOR UPDATE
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
WHERE "t0"."book_id" = 'B004' AND "t0"."needs_repair" IS DISTINCT FROM true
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
WHERE "t0"."book_id" = 'B004' AND ("t0"."rare" = true AND 'agent' = 'agent')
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
SELECT "book_id" AS "book_id", "status" AS "status" FROM "books" WHERE "book_id" = ANY(%s) ORDER BY "book_id" FOR UPDATE
;
UPDATE "books" SET "status" = %s WHERE "book_id" = ANY(%s)
;
SELECT "t0"."book_id" AS "book_id"
FROM "books" "t0"
WHERE "t0"."book_id" = 'B004'
ORDER BY "t0"."book_id" ASC
;
SELECT pg_advisory_xact_lock(hashtext(%s))
;
SELECT max("loan_id") AS m FROM "loans" WHERE "loan_id" ~ %s
;
INSERT INTO "loans" ("member_id", "book_id", "loaned_at", "created_at", "loan_id") VALUES (%s, %s, %s, %s, %s)
;
SELECT approval_id, expires_at, requested_by FROM minionto.approval_requests
                WHERE status = 'pending' AND action = %s AND target_pk = %s AND params = %s
                  AND (expires_at IS NULL OR expires_at >= %s)
                ORDER BY created_at LIMIT 1
;
INSERT INTO minionto.action_log
                (execution_id, action, object_type, target_pk, actor, params, status, messages, changes, approval_id,
                 error)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
;
SELECT pg_advisory_xact_lock(hashtext(%s))
;
SELECT row_hash FROM minionto.action_log WHERE row_hash IS NOT NULL
                ORDER BY seq DESC LIMIT 1
;
UPDATE minionto.action_log l SET prev_hash = %s, row_hash = minionto.log_digest(%s, l)
                WHERE execution_id = %s
;
SELECT *, (expires_at IS NOT NULL AND expires_at < %s) AS overdue
                FROM minionto.approval_requests WHERE status = 'pending' ORDER BY created_at
;
SELECT * FROM minionto.approval_requests WHERE approval_id = %s FOR UPDATE
;
SELECT set_config('lock_timeout', %s, true)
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
SELECT 1 FROM "books" WHERE "book_id" = %s FOR UPDATE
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
WHERE "t0"."book_id" = 'B004' AND "t0"."needs_repair" IS DISTINCT FROM true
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
SELECT "book_id" AS "book_id", "status" AS "status" FROM "books" WHERE "book_id" = ANY(%s) ORDER BY "book_id" FOR UPDATE
;
UPDATE "books" SET "status" = %s WHERE "book_id" = ANY(%s)
;
SELECT "t0"."book_id" AS "book_id"
FROM "books" "t0"
WHERE "t0"."book_id" = 'B004'
ORDER BY "t0"."book_id" ASC
;
SELECT pg_advisory_xact_lock(hashtext(%s))
;
SELECT max("loan_id") AS m FROM "loans" WHERE "loan_id" ~ %s
;
INSERT INTO "loans" ("member_id", "book_id", "loaned_at", "created_at", "loan_id") VALUES (%s, %s, %s, %s, %s)
;
INSERT INTO minionto.state_transitions
                    (execution_id, action, object_type, target_pk, property, from_state, to_state, actor)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
;
INSERT INTO minionto.outbox (event_type, execution_id, object_type, target_pk, payload)
                VALUES (%s, %s, %s, %s, %s)
;
INSERT INTO minionto.action_log
                (execution_id, action, object_type, target_pk, actor, params, status, messages, changes, approval_id,
                 error)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
;
SELECT pg_advisory_xact_lock(hashtext(%s))
;
SELECT row_hash FROM minionto.action_log WHERE row_hash IS NOT NULL
                ORDER BY seq DESC LIMIT 1
;
UPDATE minionto.action_log l SET prev_hash = %s, row_hash = minionto.log_digest(%s, l)
                WHERE execution_id = %s
;
UPDATE minionto.approval_requests
                SET status = %s, decided_by = %s, decided_at = clock_timestamp(), comment = %s, execution_id = %s
                WHERE approval_id = %s
;
INSERT INTO minionto.outbox (event_type, execution_id, object_type, target_pk, payload)
                VALUES (%s, %s, %s, %s, %s)
;

-- ===== 승인 요청 → 반려, 만료 정리
SELECT set_config('lock_timeout', %s, true)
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
SELECT 1 FROM "books" WHERE "book_id" = %s FOR UPDATE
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
WHERE "t0"."book_id" = 'B004' AND "t0"."needs_repair" IS DISTINCT FROM true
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
INSERT INTO minionto.action_log
                (execution_id, action, object_type, target_pk, actor, params, status, messages, changes, approval_id,
                 error)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
;
SELECT pg_advisory_xact_lock(hashtext(%s))
;
SELECT row_hash FROM minionto.action_log WHERE row_hash IS NOT NULL
                ORDER BY seq DESC LIMIT 1
;
UPDATE minionto.action_log l SET prev_hash = %s, row_hash = minionto.log_digest(%s, l)
                WHERE execution_id = %s
;
SELECT approval_id, action, object_type, target_pk, expires_at FROM minionto.approval_requests
                    WHERE status = 'pending' AND expires_at < %s ORDER BY expires_at FOR UPDATE SKIP LOCKED
;

-- ===== 반납 (링크 객체 갱신) → 구독 → 발송 → 결과 기록
SELECT set_config('lock_timeout', %s, true)
;
SELECT 1 FROM "books" WHERE "book_id" = %s FOR UPDATE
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
SELECT "book_id" AS "book_id", "status" AS "status", "needs_repair" AS "needs_repair" FROM "books" WHERE "book_id" = ANY(%s) ORDER BY "book_id" FOR UPDATE
;
UPDATE "books" SET "status" = %s, "needs_repair" = %s WHERE "book_id" = ANY(%s)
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
SELECT "loan_id" AS "loan_id", "returned_at" AS "returned_at" FROM "loans" WHERE "loan_id" = ANY(%s) ORDER BY "loan_id" FOR UPDATE
;
UPDATE "loans" SET "returned_at" = %s WHERE "loan_id" = ANY(%s)
;
INSERT INTO minionto.state_transitions
                    (execution_id, action, object_type, target_pk, property, from_state, to_state, actor)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
;
INSERT INTO minionto.outbox (event_type, execution_id, object_type, target_pk, payload)
                VALUES (%s, %s, %s, %s, %s)
;
INSERT INTO minionto.action_log
                (execution_id, action, object_type, target_pk, actor, params, status, messages, changes, approval_id,
                 error)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
;
SELECT pg_advisory_xact_lock(hashtext(%s))
;
SELECT row_hash FROM minionto.action_log WHERE row_hash IS NOT NULL
                ORDER BY seq DESC LIMIT 1
;
UPDATE minionto.action_log l SET prev_hash = %s, row_hash = minionto.log_digest(%s, l)
                WHERE execution_id = %s
;
SELECT o.* FROM minionto.outbox o
                    WHERE o.event_type = %s AND NOT EXISTS (
                        SELECT 1 FROM minionto.event_deliveries d WHERE d.subscriber = %s AND d.event_id = o.event_id)
                    ORDER BY o.event_id LIMIT %s
;
INSERT INTO minionto.event_deliveries (subscriber, event_id, status) VALUES (%s, %s, 'skipped')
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
WHERE "t0"."book_id" = 'B002' AND "t0"."needs_repair" IS DISTINCT FROM true
ORDER BY "t0"."book_id" ASC
LIMIT 1
;
SELECT set_config('lock_timeout', %s, true)
;
INSERT INTO minionto.idempotency_keys (actor_id, key, request_hash, action, target_pk, execution_id)
                VALUES (%s, %s, %s, %s, %s, %s) ON CONFLICT (actor_id, key) DO NOTHING RETURNING key
;
SELECT 1 FROM "books" WHERE "book_id" = %s FOR UPDATE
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
WHERE "t0"."book_id" = 'B002' AND "t0"."needs_repair" IS DISTINCT FROM true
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
SELECT "book_id" AS "book_id", "status" AS "status" FROM "books" WHERE "book_id" = ANY(%s) ORDER BY "book_id" FOR UPDATE
;
UPDATE "books" SET "status" = %s WHERE "book_id" = ANY(%s)
;
INSERT INTO minionto.state_transitions
                    (execution_id, action, object_type, target_pk, property, from_state, to_state, actor)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
;
INSERT INTO minionto.action_log
                (execution_id, action, object_type, target_pk, actor, params, status, messages, changes, approval_id,
                 error)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
;
SELECT pg_advisory_xact_lock(hashtext(%s))
;
SELECT row_hash FROM minionto.action_log WHERE row_hash IS NOT NULL
                ORDER BY seq DESC LIMIT 1
;
UPDATE minionto.action_log l SET prev_hash = %s, row_hash = minionto.log_digest(%s, l)
                WHERE execution_id = %s
;
UPDATE minionto.idempotency_keys SET response = %s WHERE actor_id = %s AND key = %s
;
UPDATE minionto.event_deliveries SET execution_id = %s WHERE subscriber = %s AND event_id = %s
;
UPDATE minionto.event_deliveries SET status = %s, result = %s, detail = %s
                             WHERE subscriber = %s AND event_id = %s
;
SELECT o.* FROM minionto.outbox o
                    WHERE o.status = 'pending' AND o.event_type = ANY(%s) AND o.next_attempt_at <= clock_timestamp()
                      AND NOT EXISTS (                       -- 같은 대상의 앞선 이벤트가 아직 끝나지 않았으면 기다린다
                          SELECT 1 FROM minionto.outbox p
                          WHERE p.object_type = o.object_type AND p.target_pk = o.target_pk
                            AND p.event_id < o.event_id AND p.status = 'pending' AND p.event_type = ANY(%s))
                    ORDER BY o.event_id LIMIT %s
                    FOR UPDATE SKIP LOCKED
;
SELECT set_config('lock_timeout', %s, true)
;
INSERT INTO minionto.idempotency_keys (actor_id, key, request_hash, action, target_pk, execution_id)
                VALUES (%s, %s, %s, %s, %s, %s) ON CONFLICT (actor_id, key) DO NOTHING RETURNING key
;
SELECT 1 FROM "books" WHERE "book_id" = %s FOR UPDATE
;
SELECT "t0"."book_id" AS "book_id"
FROM "books" "t0"
WHERE "t0"."book_id" = 'B002'
ORDER BY "t0"."book_id" ASC
;
SELECT pg_advisory_xact_lock(hashtext(%s))
;
SELECT max("notice_id") AS m FROM "notices" WHERE "notice_id" ~ %s
;
INSERT INTO "notices" ("event_id", "event_type", "book_id", "channel", "attempts", "sent_at", "notice_id") VALUES (%s, %s, %s, %s, %s, %s, %s)
;
INSERT INTO minionto.action_log
                (execution_id, action, object_type, target_pk, actor, params, status, messages, changes, approval_id,
                 error)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
;
SELECT pg_advisory_xact_lock(hashtext(%s))
;
SELECT row_hash FROM minionto.action_log WHERE row_hash IS NOT NULL
                ORDER BY seq DESC LIMIT 1
;
UPDATE minionto.action_log l SET prev_hash = %s, row_hash = minionto.log_digest(%s, l)
                WHERE execution_id = %s
;
UPDATE minionto.idempotency_keys SET response = %s WHERE actor_id = %s AND key = %s
;
UPDATE minionto.outbox SET status = 'published', published_at = clock_timestamp(),
                attempts = %s, last_error = %s WHERE event_id = %s
;
SELECT set_config('lock_timeout', %s, true)
;
INSERT INTO minionto.idempotency_keys (actor_id, key, request_hash, action, target_pk, execution_id)
                VALUES (%s, %s, %s, %s, %s, %s) ON CONFLICT (actor_id, key) DO NOTHING RETURNING key
;
SELECT 1 FROM "books" WHERE "book_id" = %s FOR UPDATE
;
SELECT "t0"."book_id" AS "book_id"
FROM "books" "t0"
WHERE "t0"."book_id" = 'B004'
ORDER BY "t0"."book_id" ASC
;
SELECT pg_advisory_xact_lock(hashtext(%s))
;
SELECT max("notice_id") AS m FROM "notices" WHERE "notice_id" ~ %s
;
INSERT INTO "notices" ("event_id", "event_type", "book_id", "channel", "attempts", "sent_at", "notice_id") VALUES (%s, %s, %s, %s, %s, %s, %s)
;
INSERT INTO minionto.action_log
                (execution_id, action, object_type, target_pk, actor, params, status, messages, changes, approval_id,
                 error)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
;
SELECT pg_advisory_xact_lock(hashtext(%s))
;
SELECT row_hash FROM minionto.action_log WHERE row_hash IS NOT NULL
                ORDER BY seq DESC LIMIT 1
;
UPDATE minionto.action_log l SET prev_hash = %s, row_hash = minionto.log_digest(%s, l)
                WHERE execution_id = %s
;
UPDATE minionto.idempotency_keys SET response = %s WHERE actor_id = %s AND key = %s
;
UPDATE minionto.outbox SET status = 'published', published_at = clock_timestamp(),
                attempts = %s, last_error = %s WHERE event_id = %s
;
SELECT count(*) AS n FROM minionto.outbox WHERE status = 'pending' AND event_type = ANY(%s)
;

-- ===== 이력 · 감사
SELECT t.created_at, t.property, t.from_state, t.to_state, t.action,
                       t.actor->>'id' AS actor_id, t.actor->>'type' AS actor_type, t.execution_id
                FROM minionto.state_transitions t
                WHERE t.object_type = %s AND t.target_pk = %s
                ORDER BY t.created_at, t.transition_id
;
SELECT * FROM minionto.action_log
                             WHERE (object_type = %s AND target_pk = %s) OR changes @> %s::jsonb
                             ORDER BY seq
;
SELECT * FROM minionto.approval_requests WHERE object_type = %s AND target_pk = %s
;
SELECT o.*, coalesce(l.created_at, o.created_at) AS at FROM minionto.outbox o
                             LEFT JOIN minionto.action_log l ON l.execution_id = o.execution_id
                             WHERE o.object_type = %s AND o.target_pk = %s
;
SELECT * FROM minionto.policy_decisions WHERE object_type = %s AND target_pk = %s
;
SELECT * FROM minionto.action_log WHERE execution_id = %s
;
SELECT object_type, target_pk, from_state, to_state
                                          FROM minionto.state_transitions WHERE execution_id = %s
                                          ORDER BY transition_id
;
SELECT event_id, event_type, status, attempts, published_at FROM minionto.outbox
                              WHERE execution_id = %s ORDER BY event_id
;
SELECT subscriber, status, result, execution_id, detail
                                          FROM minionto.event_deliveries WHERE event_id = %s
;
SELECT "t0"."notice_id" AS "notice_id",
       "t0"."event_id" AS "event_id",
       "t0"."event_type" AS "event_type",
       "t0"."book_id" AS "book_id",
       "t0"."channel" AS "channel",
       "t0"."attempts" AS "attempts",
       "t0"."sent_at" AS "sent_at"
FROM "notices" "t0"
WHERE "t0"."event_id" = 6
ORDER BY "t0"."notice_id" ASC, "t0"."notice_id" ASC
;
SELECT seq, execution_id, action, prev_hash, row_hash,
                                  minionto.log_digest(prev_hash, l) AS recomputed,
                                  lag(row_hash) OVER (ORDER BY seq) AS actual_prev
                           FROM minionto.action_log l WHERE row_hash IS NOT NULL ORDER BY seq
;
SELECT l.execution_id, l.action, l.changes,
                                    (SELECT count(*) FROM minionto.state_transitions t
                                     WHERE t.execution_id = l.execution_id) AS n
                             FROM minionto.action_log l WHERE l.status = 'completed'
;
SELECT o.event_id, o.event_type FROM minionto.outbox o
                             WHERE NOT (o.event_type = ANY(%s)) AND NOT EXISTS (
                                 SELECT 1 FROM minionto.action_log l WHERE l.execution_id = o.execution_id)
;
SELECT changes FROM minionto.action_log WHERE status = 'completed' ORDER BY seq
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
SELECT actor->>'type' AS actor_type, status, count(*) AS n FROM minionto.action_log
                                   GROUP BY 1, 2 ORDER BY 1, 2
;
SELECT status, count(*) AS n,
                                        round(avg(extract(epoch FROM decided_at - created_at))::numeric, 1) AS avg_sec
                                     FROM minionto.approval_requests GROUP BY 1 ORDER BY 1
;
SELECT status, count(*) AS n FROM minionto.outbox GROUP BY 1 ORDER BY 1
;
SELECT subscriber, status, result, count(*) AS n FROM minionto.event_deliveries
                                      GROUP BY 1, 2, 3 ORDER BY 1, 2, 3
;
SELECT decision, kind, count(*) AS n FROM minionto.policy_decisions
                                  GROUP BY 1, 2 ORDER BY 1, 2
;
SELECT count(*) AS keys, coalesce(sum(replays), 0) AS replays
                                       FROM minionto.idempotency_keys
;
SELECT created_at, actor->>'id' AS actor_id, actor->>'type' AS actor_type, decision, kind,
                       object_type, target_pk, policy, detail
                FROM minionto.policy_decisions ORDER BY decision_id DESC LIMIT %s
;
DELETE FROM minionto.idempotency_keys WHERE created_at < now() - %s::interval
