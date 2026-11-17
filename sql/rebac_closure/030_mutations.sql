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
--      T, the pairs (u, A) with A in ancestors(N) and u in users(M).
--      Only these pairs can lose support: a fact all of whose derivations use a
--      removed edge has its user below M and its node above N. Every such pair
--      is a closure row (u reaches A via A -> ... -> N -> M -> ... -> u in the
--      old graph, and the closure is complete), so D is computed as the
--      product without probing the closure - which also keeps step 1 free of
--      the closure table's statistics (a stale estimate made the probe a
--      quadratic plan right after a load).
--   2. Revoke the tuple (valid_to = now()).
--   3. Rederive R within D on the NEW graph, as a least fixpoint:
--        (u, A) in D is rederived if A has an edge to user u, or an edge to a
--        node B with (u, B) in (closure minus D) or (u, B) already rederived.
--      Rederivation only starts from facts outside D, so pairs that merely
--      support each other around a cycle are NOT rederived.
--   4. Delete D minus R. Rederived rows are never physically deleted, so
--      closure_deleted counts net removals; a revocation inserts nothing.
--   EVALUATION of step 3 (set-based, no recursion over (user, node) pairs):
--     base(u, A): (u, A) in D and A has a new-graph edge to user u, or to a node
--                 B with (u, B) in closure minus D.
--     reach(A, A0): A reaches A0 using new-graph edges between CANDIDATE NODES
--                 (reflexive; a recursion over the small node graph only).
--     R = { (u, A) in D : exists A0 with reach(A, A0) and base(u, A0) }.
--   R equals the least fixpoint above. (<=) Unroll the fixpoint: a rederived
--   fact has a path A -> ... -> A0 through nodes whose (u, .) are candidates,
--   ending in a base fact. (=>) Given reach(A, A0) and base(u, A0), u is
--   reachable in the new graph from every node X on the path, so each (u, X)
--   is a closure row. Let X_j be the first node after A with (u, X_j) NOT in D;
--   then (u, X_{j-1}) is a base fact via the edge X_{j-1} -> X_j, and the
--   prefix lies in D. If there is no such node, the whole path lies in D.
--   STAGING: D, its distinct nodes, their new-graph edges, base and reach are
--   materialized in session temp tables (pg_temp.rc_*) and ANALYZEd before
--   the next step is planned (dynamic EXECUTE, so each step is planned with
--   current statistics). CTEs carry no column statistics: the planner
--   estimated multi-column joins between them at ~1 row and chose quadratic
--   nested loops (a 144k-candidate revoke hit a 1500 s timeout with the same
--   algorithm written as one CTE statement). Earlier versions
--   also scanned D per candidate (137 s for one nested-group revoke at 3.6k
--   tuples) and recursed over (user, node) pairs (95 s for one folder move).
--   Cost: a revocation writes to temp tables and runs up to five ANALYZEs
--   (skipped when D has under 1000 rows); temp-table statistics churn
--   pg_statistic, which autovacuum cleans. The first revocation in a session
--   creates the tables (catalog writes).
--
-- REBUILD: applies the difference to a full recomputation, user batch by user
-- batch (insert missing rows, delete extra rows). Unlike TRUNCATE this is
-- MVCC-safe - a concurrent REPEATABLE READ reader keeps seeing the old closure -
-- and takes no ACCESS EXCLUSIVE lock. Counts are the real changes.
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


-- Session scratch tables for revoke_tuple's rederivation (see header, STAGING).
-- Created on first use in a session and emptied at the start of every call (a
-- transaction may revoke several tuples, e.g. move_object). Not ON COMMIT
-- DELETE ROWS: the commit-time truncate of five tables and two indexes cost
-- ~5 ms per revoking transaction (measured on the development machine), more
-- than the rest of a small revocation.
CREATE OR REPLACE FUNCTION rebac_closure._scratch_reset()
RETURNS void
LANGUAGE plpgsql
AS $$
BEGIN
    IF to_regclass('pg_temp.rc_cand') IS NULL THEN
        -- D: candidate closure rows
        CREATE TEMP TABLE rc_cand (user_id bigint NOT NULL, permission text NOT NULL,
                                   object_type text NOT NULL, object_id bigint NOT NULL,
                                   PRIMARY KEY (user_id, permission, object_type, object_id));
        -- distinct candidate nodes
        CREATE TEMP TABLE rc_node (object_type text NOT NULL, object_id bigint NOT NULL, permission text NOT NULL,
                                   PRIMARY KEY (object_type, object_id, permission));
        -- new-graph outgoing edges of candidate nodes (next_rel NULL = user leaf)
        CREATE TEMP TABLE rc_edge (object_type text NOT NULL, object_id bigint NOT NULL, permission text NOT NULL,
                                   next_type text NOT NULL, next_id bigint NOT NULL, next_rel text NULL);
        -- base facts (subset of D)
        CREATE TEMP TABLE rc_base (user_id bigint NOT NULL, permission text NOT NULL,
                                   object_type text NOT NULL, object_id bigint NOT NULL);
        -- reflexive reachability among candidate nodes
        CREATE TEMP TABLE rc_reach (src_type text NOT NULL, src_id bigint NOT NULL, src_rel text NOT NULL,
                                    dst_type text NOT NULL, dst_id bigint NOT NULL, dst_rel text NOT NULL);
    ELSIF pg_total_relation_size('pg_temp.rc_cand') + pg_total_relation_size('pg_temp.rc_node')
        + pg_total_relation_size('pg_temp.rc_edge') + pg_total_relation_size('pg_temp.rc_base')
        + pg_total_relation_size('pg_temp.rc_reach') > 8 * 1024 * 1024 THEN
        -- Large (after a big revoke, or dead rows accumulated: autovacuum never
        -- processes temp tables): TRUNCATE returns the space. It assigns new
        -- relfilenodes (a catalog write), so it is reserved for this case.
        TRUNCATE pg_temp.rc_cand, pg_temp.rc_node, pg_temp.rc_edge, pg_temp.rc_base, pg_temp.rc_reach;
    ELSE
        -- Small: DELETE writes no catalog rows; opportunistic page pruning
        -- reuses the space, and the size check above bounds what is left.
        DELETE FROM pg_temp.rc_cand;
        DELETE FROM pg_temp.rc_node;
        DELETE FROM pg_temp.rc_edge;
        DELETE FROM pg_temp.rc_base;
        DELETE FROM pg_temp.rc_reach;
    END IF;
END;
$$;


CREATE OR REPLACE FUNCTION rebac_closure.revoke_tuple(p_object_type text, p_object_id bigint, p_relation text,
                                                      p_subject_type text, p_subject_id bigint,
                                                      p_subject_relation text DEFAULT NULL)
RETURNS TABLE (tuples_inserted integer, tuples_revoked integer, closure_inserted bigint, closure_deleted bigint)
LANGUAGE plpgsql
AS $$
DECLARE
    v_n       bigint;
    v_big     boolean;
    v_tuples  integer;
    v_deleted bigint := 0;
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

    PERFORM rebac_closure._scratch_reset();

    -- (1) Candidates D in the OLD graph: ancestors(N) x users(M) for every edge N -> M.
    -- No join with the closure: each such pair IS a closure row (see header).
    INSERT INTO pg_temp.rc_cand (user_id, permission, object_type, object_id)
    SELECT DISTINCT u.user_id, a.node_rel, a.node_type, a.node_id
      FROM rebac_closure._tuple_edges(p_object_type, p_object_id, p_relation,
                                      p_subject_type, p_subject_id, p_subject_relation) AS e
      CROSS JOIN LATERAL rebac_closure._ancestors(e.from_type, e.from_id, e.from_rel) AS a
      CROSS JOIN LATERAL rebac_closure._users_of(e.to_type, e.to_id, e.to_rel) AS u;
    GET DIAGNOSTICS v_n = ROW_COUNT;

    -- (2) Revoke the tuple (raises 55000 on a transaction-time conflict).
    v_tuples := public.tuple_revoke(p_object_type, p_object_id, p_relation,
                                    p_subject_type, p_subject_id, p_subject_relation);

    IF v_n = 0 THEN
        RETURN QUERY SELECT 0, v_tuples, 0::bigint, 0::bigint;
        RETURN;
    END IF;
    -- Statistics matter once D is large: every later step joins against D, so
    -- even a small scratch table (e.g. 800 edges) needs them - without, the
    -- edge x D join was estimated at 6 rows instead of 378k and planned as a
    -- nested loop. Below the threshold even a quadratic plan is ~10^6 steps and
    -- ANALYZE (a fixed cost per call) is skipped.
    v_big := v_n >= 1000;
    IF v_big THEN ANALYZE pg_temp.rc_cand; END IF;

    -- (3) Rederive on the NEW graph (see header). Each step is a dynamic
    -- statement, so it is planned after the previous step's ANALYZE.
    EXECUTE $q$
        INSERT INTO pg_temp.rc_node (object_type, object_id, permission)
        SELECT DISTINCT d.object_type, d.object_id, d.permission
          FROM pg_temp.rc_cand AS d
    $q$;
    IF v_big THEN ANALYZE pg_temp.rc_node; END IF;

    -- outgoing new-graph edges of every candidate node, computed once per node
    EXECUTE $q$
        INSERT INTO pg_temp.rc_edge (object_type, object_id, permission, next_type, next_id, next_rel)
        SELECT n.object_type, n.object_id, n.permission, e.next_type, e.next_id, e.next_rel
          FROM pg_temp.rc_node AS n
         CROSS JOIN LATERAL rebac_closure._edges(n.object_type, n.object_id, n.permission) AS e
    $q$;
    IF v_big THEN ANALYZE pg_temp.rc_edge; END IF;

    -- base(u, A): (u, A) in D with a new-graph edge from A to user u, or to a
    -- node B with (u, B) in closure minus D
    EXECUTE $q$
        INSERT INTO pg_temp.rc_base (user_id, permission, object_type, object_id)
        SELECT d.user_id, d.permission, d.object_type, d.object_id
          FROM pg_temp.rc_cand AS d
          JOIN pg_temp.rc_edge AS e
            ON e.object_type = d.object_type AND e.object_id = d.object_id AND e.permission = d.permission
         WHERE e.next_rel IS NULL
           AND e.next_id = d.user_id
        UNION
        SELECT d.user_id, d.permission, d.object_type, d.object_id
          FROM pg_temp.rc_cand AS d
          JOIN pg_temp.rc_edge AS e
            ON e.object_type = d.object_type AND e.object_id = d.object_id AND e.permission = d.permission
          JOIN rebac_closure.closure AS c
            ON c.user_id = d.user_id AND c.permission = e.next_rel
           AND c.object_type = e.next_type AND c.object_id = e.next_id
         WHERE NOT EXISTS (SELECT 1 FROM pg_temp.rc_cand AS d2
                            WHERE d2.user_id = d.user_id AND d2.permission = e.next_rel
                              AND d2.object_type = e.next_type AND d2.object_id = e.next_id)
    $q$;
    IF v_big THEN ANALYZE pg_temp.rc_base; END IF;

    -- reach(A, A0): reflexive reachability over new-graph edges between candidate nodes
    EXECUTE $q$
        INSERT INTO pg_temp.rc_reach (src_type, src_id, src_rel, dst_type, dst_id, dst_rel)
        WITH RECURSIVE r (src_type, src_id, src_rel, dst_type, dst_id, dst_rel) AS (
            SELECT n.object_type, n.object_id, n.permission, n.object_type, n.object_id, n.permission
              FROM pg_temp.rc_node AS n
            UNION
            SELECT r.src_type, r.src_id, r.src_rel, e.next_type, e.next_id, e.next_rel
              FROM r
              JOIN pg_temp.rc_edge AS e
                ON e.object_type = r.dst_type AND e.object_id = r.dst_id AND e.permission = r.dst_rel
              JOIN pg_temp.rc_node AS n
                ON n.object_type = e.next_type AND n.object_id = e.next_id AND n.permission = e.next_rel
        )
        SELECT r.src_type, r.src_id, r.src_rel, r.dst_type, r.dst_id, r.dst_rel FROM r
    $q$;
    IF v_big THEN ANALYZE pg_temp.rc_reach; END IF;

    -- (4) Delete D minus R, where R = { (u, A) in D : reach(A, A0) and base(u, A0) }.
    -- EXCEPT is a set operation (hashed or sorted), never a per-row nested loop.
    EXECUTE $q$
        DELETE FROM rebac_closure.closure AS c
         USING (SELECT d.user_id, d.permission, d.object_type, d.object_id
                  FROM pg_temp.rc_cand AS d
                EXCEPT
                SELECT d.user_id, d.permission, d.object_type, d.object_id
                  FROM pg_temp.rc_cand AS d
                  JOIN pg_temp.rc_reach AS r
                    ON r.src_type = d.object_type AND r.src_id = d.object_id AND r.src_rel = d.permission
                  JOIN pg_temp.rc_base AS b
                    ON b.user_id = d.user_id
                   AND b.object_type = r.dst_type AND b.object_id = r.dst_id AND b.permission = r.dst_rel
               ) AS x
         WHERE c.user_id = x.user_id
           AND c.permission = x.permission
           AND c.object_type = x.object_type
           AND c.object_id = x.object_id
    $q$;
    GET DIAGNOSTICS v_deleted = ROW_COUNT;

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


-- Full recomputation (CLAUDE.md 4.5): make the closure equal to a full
-- recomputation by applying the difference, one user batch at a time.
-- MVCC-safe (no TRUNCATE): concurrent readers keep their snapshot's closure,
-- and no ACCESS EXCLUSIVE lock is taken. Returns the real changes.
-- Used after bulk loads and by tests (incremental state must equal a rebuild).
CREATE OR REPLACE FUNCTION rebac_closure.rebuild(p_batch_size integer DEFAULT 100)
RETURNS TABLE (closure_deleted bigint, closure_inserted bigint)
LANGUAGE plpgsql
AS $$
DECLARE
    v_batch    bigint[];
    v_deleted  bigint := 0;
    v_inserted bigint := 0;
    v_d        bigint;
    v_i        bigint;
BEGIN
    PERFORM rebac_closure._begin_write();
    FOR v_batch IN SELECT ub.batch FROM rebac_closure._user_batches(p_batch_size) AS ub LOOP
        -- One statement per batch: insert missing rows and delete extra rows of
        -- these users. The two row sets are disjoint (truth vs. non-truth rows).
        WITH truth AS MATERIALIZED (
            SELECT f.user_id, f.permission, f.object_type, f.object_id
              FROM rebac_closure._compute_for_users(v_batch) AS f
        ),
        ins AS (
            INSERT INTO rebac_closure.closure (user_id, permission, object_type, object_id)
            SELECT t.user_id, t.permission, t.object_type, t.object_id FROM truth AS t
            ON CONFLICT DO NOTHING
            RETURNING 1
        ),
        del AS (
            DELETE FROM rebac_closure.closure AS c
             WHERE c.user_id = ANY (v_batch)
               AND NOT EXISTS (SELECT 1 FROM truth AS t
                                WHERE t.user_id = c.user_id AND t.permission = c.permission
                                  AND t.object_type = c.object_type AND t.object_id = c.object_id)
            RETURNING 1
        )
        SELECT (SELECT count(*) FROM del), (SELECT count(*) FROM ins) INTO v_d, v_i;
        v_deleted := v_deleted + v_d;
        v_inserted := v_inserted + v_i;
    END LOOP;

    -- Rows of user IDs that are not (or no longer) users.
    DELETE FROM rebac_closure.closure AS c
     WHERE NOT EXISTS (SELECT 1 FROM public.users AS u WHERE u.user_id = c.user_id);
    GET DIAGNOSTICS v_d = ROW_COUNT;
    v_deleted := v_deleted + v_d;

    RETURN QUERY SELECT v_deleted, v_inserted;
END;
$$;
DROP FUNCTION IF EXISTS rebac_closure.rebuild();   -- superseded by the batched signature above
DROP FUNCTION IF EXISTS rebac_closure._scratch_analyze(regclass, bigint);   -- short-lived helper, never committed
