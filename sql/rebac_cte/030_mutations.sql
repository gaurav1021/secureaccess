-- rebac_cte/030_mutations.sql  (repeatable script)
--
-- Strategy A mutations (CLAUDE.md 4.3). Strategy A evaluates at check time, so
-- a mutation is only a write to public.relationship_tuples - no derived state.
-- The tuple writes themselves are the shared core functions in
-- sql/core/010_tuples.sql. Every mutation returns (tuples_inserted, tuples_revoked).
--
-- Semantics:
--   grant_tuple    inserts an active tuple; no-op (0, 0) if an identical active
--                  tuple already exists.
--   revoke_tuple   sets valid_to = now() on the active copy; never deletes.
--                  No-op (0, 0) if there is no active copy. Raises SQLSTATE 55000
--                  on a transaction-time conflict (see core/010_tuples.sql).
--   add_member     grant_tuple on group:<id>#member.
--   remove_member  revoke_tuple on group:<id>#member.
--   move_object    revokes EVERY active `parent` tuple of the object other than
--                  folder:<new>, then grants parent@folder:<new> if absent.
--                  Revocation and grant share one now(), so the handover is gap-free.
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
LANGUAGE sql
AS $$
    SELECT public.tuple_grant(p_object_type, p_object_id, p_relation,
                              p_subject_type, p_subject_id, p_subject_relation), 0
$$;


CREATE OR REPLACE FUNCTION rebac_cte.revoke_tuple(p_object_type text, p_object_id bigint, p_relation text,
                                                  p_subject_type text, p_subject_id bigint,
                                                  p_subject_relation text DEFAULT NULL)
RETURNS TABLE (tuples_inserted integer, tuples_revoked integer)
LANGUAGE sql
AS $$
    SELECT 0, public.tuple_revoke(p_object_type, p_object_id, p_relation,
                                  p_subject_type, p_subject_id, p_subject_relation)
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
BEGIN
    -- Serialize moves of the same object (row lock on public.objects until commit).
    -- Without it, two concurrent moves both revoke the old parent and each grants
    -- its own new parent, leaving two. After the lock is granted, the loop's fresh
    -- READ COMMITTED snapshot sees the first mover's committed parent and revokes it.
    PERFORM public.lock_object(p_object_type, p_object_id);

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
        v_revoked := v_revoked + public.tuple_revoke(p_object_type, p_object_id, 'parent',
                                                     v_old.subject_type, v_old.subject_id, v_old.subject_relation);
    END LOOP;

    RETURN QUERY SELECT public.tuple_grant(p_object_type, p_object_id, 'parent', 'folder', p_new_parent_id, NULL),
                        v_revoked;
END;
$$;
