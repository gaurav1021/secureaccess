-- rebac_cte/030_mutations.sql  (repeatable script)
--
-- Strategy A mutations (CLAUDE.md 4.3). Strategy A evaluates at check time, so
-- a mutation is only a write to public.relationship_tuples - no derived state.
-- Every mutation returns (tuples_inserted, tuples_revoked).
--
-- Semantics:
--   grant_tuple    inserts an active tuple; no-op (0, 0) if an identical active
--                  tuple already exists.
--   revoke_tuple   sets valid_to = now() on the active copy; never deletes.
--                  No-op (0, 0) if there is no active copy.
--   add_member     grant_tuple on group:<id>#member.
--   remove_member  revoke_tuple on group:<id>#member.
--   move_object    revokes EVERY active `parent` tuple of the object other than
--                  folder:<new>, then grants parent@folder:<new> if absent.
--                  Revocation and grant share one now(), so the handover is gap-free.
--
-- Transaction-time stamps: now() is the transaction START time. revoke_tuple
-- raises SQLSTATE 55000 (object_not_in_prerequisite_state) instead of writing an
-- empty or inverted interval in two cases:
--   (a) the tuple was granted in the same transaction (valid_from = now());
--   (b) the revoking transaction started before the granting transaction but
--       sees its commit (valid_from > now()); retrying in a new transaction works.
--
-- Concurrency:
--   * Concurrent revocations of the same tuple serialize on its row lock;
--     the second finds no active copy and returns (0, 0).
--   * Concurrent moves of the same object serialize on the object's row in
--     public.objects, so the object ends with exactly one parent (the last mover's).
--
-- Known limitations:
--   * valid_from/valid_to record transaction start time, not commit time.

CREATE OR REPLACE FUNCTION rebac_cte.grant_tuple(p_object_type text, p_object_id bigint, p_relation text,
                                                 p_subject_type text, p_subject_id bigint,
                                                 p_subject_relation text DEFAULT NULL)
RETURNS TABLE (tuples_inserted integer, tuples_revoked integer)
LANGUAGE plpgsql
AS $$
DECLARE
    v_n integer;
BEGIN
    -- Insert unless an identical ACTIVE tuple exists (partial unique index rt_active_uq).
    INSERT INTO public.relationship_tuples
        (object_type, object_id, relation, subject_type, subject_id, subject_relation)
    VALUES (p_object_type, p_object_id, p_relation, p_subject_type, p_subject_id, p_subject_relation)
    ON CONFLICT (object_type, object_id, relation, subject_type, subject_id, subject_relation)
        WHERE valid_to IS NULL
    DO NOTHING;
    GET DIAGNOSTICS v_n = ROW_COUNT;
    RETURN QUERY SELECT v_n, 0;
END;
$$;


CREATE OR REPLACE FUNCTION rebac_cte.revoke_tuple(p_object_type text, p_object_id bigint, p_relation text,
                                                  p_subject_type text, p_subject_id bigint,
                                                  p_subject_relation text DEFAULT NULL)
RETURNS TABLE (tuples_inserted integer, tuples_revoked integer)
LANGUAGE plpgsql
AS $$
DECLARE
    v_tuple_id   bigint;
    v_valid_from timestamptz;
BEGIN
    -- Lock the active copy, if any.
    SELECT t.tuple_id, t.valid_from
      INTO v_tuple_id, v_valid_from
      FROM public.relationship_tuples AS t
     WHERE t.object_type = p_object_type
       AND t.object_id = p_object_id
       AND t.relation = p_relation
       AND t.subject_type = p_subject_type
       AND t.subject_id = p_subject_id
       AND t.subject_relation IS NOT DISTINCT FROM p_subject_relation
       AND t.valid_to IS NULL
       FOR UPDATE;

    IF v_tuple_id IS NULL THEN
        RETURN QUERY SELECT 0, 0;
        RETURN;
    END IF;

    -- valid_to = now() must be > valid_from (rt_validity_ck). Two ways it is not:
    IF v_valid_from = now() THEN
        -- (a) the tuple was granted in this very transaction (same start timestamp).
        RAISE EXCEPTION 'cannot revoke tuple % in the transaction that granted it', v_tuple_id
            USING ERRCODE = 'object_not_in_prerequisite_state',
                  DETAIL = format('valid_from = now() = %s; the interval [valid_from, valid_to) would be empty',
                                  v_valid_from),
                  HINT = 'commit the grant first; validity intervals use transaction start time';
    ELSIF v_valid_from > now() THEN
        -- (b) this transaction STARTED BEFORE the granting transaction, but sees
        --     its commit (READ COMMITTED takes a new snapshot per statement).
        RAISE EXCEPTION 'cannot revoke tuple %: this transaction started before the transaction that granted it',
                        v_tuple_id
            USING ERRCODE = 'object_not_in_prerequisite_state',
                  DETAIL = format('valid_from = %s is later than this transaction''s start time now() = %s',
                                  v_valid_from, now()),
                  HINT = 'retry the revocation in a new transaction';
    END IF;

    UPDATE public.relationship_tuples SET valid_to = now() WHERE tuple_id = v_tuple_id;
    RETURN QUERY SELECT 0, 1;
END;
$$;


CREATE OR REPLACE FUNCTION rebac_cte.add_member(p_group_id bigint, p_subject_type text, p_subject_id bigint,
                                                p_subject_relation text DEFAULT NULL)
RETURNS TABLE (tuples_inserted integer, tuples_revoked integer)
LANGUAGE sql
AS $$
    SELECT g.tuples_inserted, g.tuples_revoked
      FROM rebac_cte.grant_tuple('group', p_group_id, 'member', p_subject_type, p_subject_id, p_subject_relation) AS g
$$;


CREATE OR REPLACE FUNCTION rebac_cte.remove_member(p_group_id bigint, p_subject_type text, p_subject_id bigint,
                                                   p_subject_relation text DEFAULT NULL)
RETURNS TABLE (tuples_inserted integer, tuples_revoked integer)
LANGUAGE sql
AS $$
    SELECT r.tuples_inserted, r.tuples_revoked
      FROM rebac_cte.revoke_tuple('group', p_group_id, 'member', p_subject_type, p_subject_id, p_subject_relation) AS r
$$;


CREATE OR REPLACE FUNCTION rebac_cte.move_object(p_object_type text, p_object_id bigint, p_new_parent_id bigint)
RETURNS TABLE (tuples_inserted integer, tuples_revoked integer)
LANGUAGE plpgsql
AS $$
DECLARE
    v_old     record;
    v_revoked integer := 0;
    v_n       integer;
BEGIN
    -- Serialize moves of the same object: lock its row in public.objects until
    -- commit. Without this, two concurrent moves both revoke the old parent and
    -- each grants its own new parent, leaving two active parents (the second
    -- mover's loop below would not see the first mover's uncommitted grant).
    -- After the lock is granted, the loop's fresh READ COMMITTED snapshot sees
    -- the first mover's committed parent and revokes it.
    PERFORM 1
       FROM public.objects AS o
      WHERE o.object_id = p_object_id
        AND o.object_type = p_object_type
        FOR UPDATE;

    -- Revoke every active parent tuple except parent@folder:<new>.
    FOR v_old IN
        SELECT t.subject_type, t.subject_id, t.subject_relation
          FROM public.relationship_tuples AS t
         WHERE t.object_type = p_object_type
           AND t.object_id = p_object_id
           AND t.relation = 'parent'
           AND t.valid_to IS NULL
           AND NOT (t.subject_type = 'folder' AND t.subject_id = p_new_parent_id AND t.subject_relation IS NULL)
         ORDER BY t.tuple_id
    LOOP
        SELECT r.tuples_revoked INTO v_n
          FROM rebac_cte.revoke_tuple(p_object_type, p_object_id, 'parent',
                                      v_old.subject_type, v_old.subject_id, v_old.subject_relation) AS r;
        v_revoked := v_revoked + v_n;
    END LOOP;

    SELECT g.tuples_inserted INTO v_n
      FROM rebac_cte.grant_tuple(p_object_type, p_object_id, 'parent', 'folder', p_new_parent_id, NULL) AS g;
    RETURN QUERY SELECT v_n, v_revoked;
END;
$$;
