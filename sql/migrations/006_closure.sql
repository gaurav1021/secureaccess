-- 006_closure.sql
-- Purpose: Strategy B's materialized closure table (CLAUDE.md 4.5).
--
-- One row per (user, userset) pair that holds in the CURRENT state:
--   (user_id, permission, object_type, object_id)  means
--   user_id has `permission` on object_type:object_id.
-- It covers every relation of every type, including group#member (which makes
-- it also the transitive group-membership closure that maintenance relies on).
--
-- Indexes:
--   closure_pk (user_id, permission, object_type, object_id)
--       check:  exact PK lookup
--       lookup: PK prefix (user_id, permission, object_type)
--   closure_object_ix (object_type, object_id, permission, user_id)
--       expand: prefix (object_type, object_id, permission), index-only
--       maintenance: "users of a userset" reads during grant/revoke
--
-- Design notes:
--   * Derived data: no foreign keys. Rows are produced only from FK-valid
--     tuples by the maintenance functions or rebac_closure.rebuild().
--   * Current state only; historical checks are served by Strategy A.
--
-- Idempotent: safe to execute more than once.

CREATE TABLE IF NOT EXISTS rebac_closure.closure (
    user_id     BIGINT NOT NULL,
    permission  TEXT   NOT NULL,
    object_type TEXT   NOT NULL,
    object_id   BIGINT NOT NULL,
    CONSTRAINT closure_pk PRIMARY KEY (user_id, permission, object_type, object_id)
);

CREATE INDEX IF NOT EXISTS closure_object_ix
    ON rebac_closure.closure (object_type, object_id, permission, user_id);
