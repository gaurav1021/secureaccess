-- rebac_closure/030_mutations.sql  (repeatable script)
--
-- Strategy B mutations with closure maintenance IN THE SAME TRANSACTION as the
-- tuple change (CLAUDE.md 4.5). Every mutation returns
--   (tuples_inserted, tuples_revoked, closure_inserted, closure_deleted).
--
-- MECHANISM: explicit procedures (not triggers), used consistently for every
-- mutation. Justification:
--   * each call returns its exact closure row counts (write amplification)
--     without side channels;
--   * public.relationship_tuples is shared with Strategy A; a trigger would
--     make Strategy A's writes pay for closure maintenance and distort its
--     write benchmarks;
--   * bulk loads (COPY) skip per-row maintenance and call rebuild() once.
--   Cost of the choice: writes that bypass these functions leave the closure
--   stale until rebac_closure.rebuild(). Tests assert incremental == rebuild.
--
-- GRANT of tuple T (incremental insertion). For each graph edge N -> M that T
-- contributes (rebac_closure._tuple_edges):
--     insert ancestors(N) x users(M)
--   where ancestors(N) are the nodes whose userset includes N's (in the new
--   graph) and users(M) come from the closure (or M itself for a user leaf).
--   Complete and sound: on a simple path A -> ... -> N -> M -> ... -> u through
--   the last new edge, the suffix uses only old edges (u in users(M)) and the
--   prefix puts A in ancestors(N).
--
-- REVOKE of tuple T (delete-and-rederive, scoped). Path counting is NOT used
-- (it is unsound on cyclic group graphs).
--   1. Candidates D (in the OLD graph, before revoking): for each edge N -> M of
--      T, the closure rows (u, A) with A in ancestors(N) and u in users(M).
--      Only these pairs can lose support: a fact all of whose derivations use a
--      removed edge has its user below M and its node above N.
--   2. Revoke the tuple (valid_to = now()).
--   3. Rederive R within D on the NEW graph, as a least fixpoint:
--        (u, A) in D is rederived if A has an edge to user u, or an edge to a
--        node B with (u, B) in (closure minus D) or (u, B) already rederived.
--      Rederivation only starts from facts outside D, so pairs that merely
--      support each other around a cycle are NOT rederived.
--   4. Delete D minus R. Rederived rows are never physically deleted, so
--      closure_deleted counts net removals; a revocation inserts nothing.
--
-- CONCURRENCY: incremental maintenance reads closure rows written by other
-- transactions; two concurrent maintainers could each miss the other's
-- uncommitted rows and lose derived facts. Every closure writer therefore takes
-- one transaction-scoped advisory lock (closure writes are serialized) and must
-- run at READ COMMITTED, so statements after the lock see committed work.
-- Other isolation levels are rejected (SQLSTATE 25000).
--
-- Known limitations:
--   * Closure writes are globally serialized (a real cost of this strategy).
--   * Current state only.

CREATE OR REPLACE FUNCTION rebac_closure._begin_write()
RETURNS void
LANGUAGE plpgsql
AS $$
BEGIN
    IF current_setting('transaction_isolation') <> 'read committed' THEN
        RAISE EXCEPTION 'rebac_closure writes require READ COMMITTED isolation (current: %)',
                        current_setting('transaction_isolation')
            USING ERRCODE = 'invalid_transaction_state';
    END IF;
    -- Serialize all closure maintainers until commit (key: 'rebac_closure' as an int8 constant).
    PERFORM pg_advisory_xact_lock(7262330180120473135);
END;
$$;


CREATE OR REPLACE FUNCTION rebac_closure.grant_tuple(p_object_type text, p_object_id bigint, p_relation text,
                                                     p_subject_type text, p_subject_id bigint,
                                                     p_subject_relation text DEFAULT NULL)
RETURNS TABLE (tuples_inserted integer, tuples_revoked integer, closure_inserted bigint, closure_deleted bigint)
LANGUAGE plpgsql
AS $$
DECLARE
    v_tuples  integer;
    v_closure bigint := 0;
BEGIN
    PERFORM rebac_closure._begin_write();
    v_tuples := public.tuple_grant(p_object_type, p_object_id, p_relation,
                                   p_subject_type, p_subject_id, p_subject_relation);
    IF v_tuples = 1 THEN
        -- ancestors(N) x users(M) for every edge N -> M of the new tuple.
        INSERT INTO rebac_closure.closure (user_id, permission, object_type, object_id)
        SELECT DISTINCT u.user_id, a.node_rel, a.node_type, a.node_id
          FROM rebac_closure._tuple_edges(p_object_type, p_object_id, p_relation,
                                          p_subject_type, p_subject_id, p_subject_relation) AS e
          CROSS JOIN LATERAL rebac_closure._ancestors(e.from_type, e.from_id, e.from_rel) AS a
          CROSS JOIN LATERAL rebac_closure._users_of(e.to_type, e.to_id, e.to_rel) AS u
        ON CONFLICT DO NOTHING;
        GET DIAGNOSTICS v_closure = ROW_COUNT;
    END IF;
    RETURN QUERY SELECT v_tuples, 0, v_closure, 0::bigint;
END;
$$;


CREATE OR REPLACE FUNCTION rebac_closure.revoke_tuple(p_object_type text, p_object_id bigint, p_relation text,
                                                      p_subject_type text, p_subject_id bigint,
                                                      p_subject_relation text DEFAULT NULL)
RETURNS TABLE (tuples_inserted integer, tuples_revoked integer, closure_inserted bigint, closure_deleted bigint)
LANGUAGE plpgsql
AS $$
DECLARE
    v_candidates rebac_closure.closure[];
    v_tuples     integer;
    v_deleted    bigint := 0;
BEGIN
    PERFORM rebac_closure._begin_write();

    -- Nothing to do unless an active copy exists (tuple_revoke re-checks under a row lock).
    IF NOT EXISTS (SELECT 1 FROM public.relationship_tuples AS t
                    WHERE t.object_type = p_object_type AND t.object_id = p_object_id
                      AND t.relation = p_relation AND t.subject_type = p_subject_type
                      AND t.subject_id = p_subject_id
                      AND t.subject_relation IS NOT DISTINCT FROM p_subject_relation
                      AND t.valid_to IS NULL) THEN
        RETURN QUERY SELECT 0, 0, 0::bigint, 0::bigint;
        RETURN;
    END IF;

    -- (1) Candidates in the OLD graph: closure rows (u, A), A in ancestors(N), u in users(M).
    SELECT array_agg(DISTINCT c)
      INTO v_candidates
      FROM rebac_closure._tuple_edges(p_object_type, p_object_id, p_relation,
                                      p_subject_type, p_subject_id, p_subject_relation) AS e
      CROSS JOIN LATERAL rebac_closure._ancestors(e.from_type, e.from_id, e.from_rel) AS a
      CROSS JOIN LATERAL rebac_closure._users_of(e.to_type, e.to_id, e.to_rel) AS u
      JOIN rebac_closure.closure AS c
        ON c.user_id = u.user_id
       AND c.permission = a.node_rel
       AND c.object_type = a.node_type
       AND c.object_id = a.node_id;

    -- (2) Revoke the tuple (raises 55000 on a transaction-time conflict).
    v_tuples := public.tuple_revoke(p_object_type, p_object_id, p_relation,
                                    p_subject_type, p_subject_id, p_subject_relation);

    -- (3) + (4) Rederive on the new graph; delete candidates that are not rederived.
    IF v_candidates IS NOT NULL THEN
        WITH RECURSIVE
        d (user_id, permission, object_type, object_id) AS MATERIALIZED (
            SELECT x.user_id, x.permission, x.object_type, x.object_id
              FROM unnest(v_candidates) AS x
        ),
        kept (user_id, permission, object_type, object_id) AS (
            -- base: a candidate directly supported by a user edge or by a non-candidate fact
            SELECT d.user_id, d.permission, d.object_type, d.object_id
              FROM d
             WHERE EXISTS (
                   SELECT 1
                     FROM rebac_closure._edges(d.object_type, d.object_id, d.permission) AS e
                    WHERE (e.next_rel IS NULL AND e.next_id = d.user_id)
                       OR (e.next_rel IS NOT NULL
                           AND EXISTS (SELECT 1 FROM rebac_closure.closure AS c
                                        WHERE c.user_id = d.user_id AND c.permission = e.next_rel
                                          AND c.object_type = e.next_type AND c.object_id = e.next_id)
                           AND NOT EXISTS (SELECT 1 FROM d AS d2
                                            WHERE d2.user_id = d.user_id AND d2.permission = e.next_rel
                                              AND d2.object_type = e.next_type AND d2.object_id = e.next_id)))
            UNION
            -- step: a candidate with an edge into an already rederived fact's userset
            SELECT d.user_id, d.permission, d.object_type, d.object_id
              FROM kept AS k
              CROSS JOIN LATERAL rebac_closure._reverse_edges(k.object_type, k.object_id, k.permission) AS p
              JOIN d
                ON d.user_id = k.user_id
               AND d.permission = p.prev_rel
               AND d.object_type = p.prev_type
               AND d.object_id = p.prev_id
        )
        DELETE FROM rebac_closure.closure AS c
         USING d
         WHERE c.user_id = d.user_id
           AND c.permission = d.permission
           AND c.object_type = d.object_type
           AND c.object_id = d.object_id
           AND NOT EXISTS (SELECT 1 FROM kept AS k
                            WHERE k.user_id = d.user_id AND k.permission = d.permission
                              AND k.object_type = d.object_type AND k.object_id = d.object_id);
        GET DIAGNOSTICS v_deleted = ROW_COUNT;
    END IF;

    RETURN QUERY SELECT 0, v_tuples, 0::bigint, v_deleted;
END;
$$;


CREATE OR REPLACE FUNCTION rebac_closure.add_member(p_group_id bigint, p_subject_type text, p_subject_id bigint,
                                                    p_subject_relation text DEFAULT NULL)
RETURNS TABLE (tuples_inserted integer, tuples_revoked integer, closure_inserted bigint, closure_deleted bigint)
LANGUAGE sql
AS $$
    SELECT g.tuples_inserted, g.tuples_revoked, g.closure_inserted, g.closure_deleted
      FROM rebac_closure.grant_tuple('group', p_group_id, 'member',
                                     p_subject_type, p_subject_id, p_subject_relation) AS g
$$;


CREATE OR REPLACE FUNCTION rebac_closure.remove_member(p_group_id bigint, p_subject_type text, p_subject_id bigint,
                                                       p_subject_relation text DEFAULT NULL)
RETURNS TABLE (tuples_inserted integer, tuples_revoked integer, closure_inserted bigint, closure_deleted bigint)
LANGUAGE sql
AS $$
    SELECT r.tuples_inserted, r.tuples_revoked, r.closure_inserted, r.closure_deleted
      FROM rebac_closure.revoke_tuple('group', p_group_id, 'member',
                                      p_subject_type, p_subject_id, p_subject_relation) AS r
$$;


-- Same tuple semantics as rebac_cte.move_object. The new parent is granted
-- BEFORE the old ones are revoked, so closure rows supported by both the old and
-- the new parent are never deleted and re-inserted.
CREATE OR REPLACE FUNCTION rebac_closure.move_object(p_object_type text, p_object_id bigint, p_new_parent_id bigint)
RETURNS TABLE (tuples_inserted integer, tuples_revoked integer, closure_inserted bigint, closure_deleted bigint)
LANGUAGE plpgsql
AS $$
DECLARE
    v_old record;
    v_g   record;
    v_r   record;
    v_ti  integer := 0;
    v_tr  integer := 0;
    v_ci  bigint := 0;
    v_cd  bigint := 0;
BEGIN
    PERFORM rebac_closure._begin_write();
    PERFORM public.lock_object(p_object_type, p_object_id);   -- serialize moves of this object

    SELECT g.tuples_inserted, g.closure_inserted INTO v_g
      FROM rebac_closure.grant_tuple(p_object_type, p_object_id, 'parent', 'folder', p_new_parent_id, NULL) AS g;
    v_ti := v_g.tuples_inserted;
    v_ci := v_g.closure_inserted;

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
        SELECT r.tuples_revoked, r.closure_deleted INTO v_r
          FROM rebac_closure.revoke_tuple(p_object_type, p_object_id, 'parent',
                                          v_old.subject_type, v_old.subject_id, v_old.subject_relation) AS r;
        v_tr := v_tr + v_r.tuples_revoked;
        v_cd := v_cd + v_r.closure_deleted;
    END LOOP;

    RETURN QUERY SELECT v_ti, v_tr, v_ci, v_cd;
END;
$$;


-- Full recomputation (CLAUDE.md 4.5): replace the closure with compute_full().
-- Used after bulk loads and by tests (incremental state must equal a rebuild).
CREATE OR REPLACE FUNCTION rebac_closure.rebuild()
RETURNS TABLE (closure_deleted bigint, closure_inserted bigint)
LANGUAGE plpgsql
AS $$
DECLARE
    v_deleted  bigint;
    v_inserted bigint;
BEGIN
    PERFORM rebac_closure._begin_write();
    SELECT count(*) INTO v_deleted FROM rebac_closure.closure;
    TRUNCATE rebac_closure.closure;
    INSERT INTO rebac_closure.closure (user_id, permission, object_type, object_id)
    SELECT f.user_id, f.permission, f.object_type, f.object_id FROM rebac_closure.compute_full() AS f;
    GET DIAGNOSTICS v_inserted = ROW_COUNT;
    RETURN QUERY SELECT v_deleted, v_inserted;
END;
$$;
