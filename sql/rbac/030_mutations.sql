-- rbac/030_mutations.sql  (repeatable script)
--
-- Strategy C mutations (CLAUDE.md 4.6). Each one writes the tuple (the shared
-- source of truth, as in Strategies A and B) and applies the resulting change
-- to the RBAC0 tables in the same transaction. Every mutation returns
--   (tuples_inserted, tuples_revoked, rbac_inserted, rbac_deleted)
-- where the rbac counts are assignment rows (user_roles + role_permissions)
-- inserted and deleted: the real write cost of RBAC. For example, adding a
-- document to a folder inserts a role_permissions row for every role that can
-- view the folder; adding a user to a nested group inserts a user_roles row
-- for the group and for every enclosing group. Catalogue rows (roles,
-- permissions, created on first use) are not counted; rbac.stats() reports them.
--
-- MECHANISM: explicit procedures, as in Strategy B (see 010_graph.sql).
-- Grants insert the new assignments incrementally (GRANT); revocations delete
-- the candidate assignments that no longer hold after a scoped re-check (REVOKE). Phase 6 changed grants from
-- recomputation to incremental insertion after the smoke benchmark showed
-- recomputation costing RBAC grants several times Strategy B's.
--
-- CONCURRENCY: as in Strategy B, maintenance reads assignments and tuples
-- written by other transactions, so RBAC writers take one transaction-scoped
-- advisory lock (a different key from Strategy B's) and must run at READ
-- COMMITTED (SQLSTATE 25000 otherwise).
--
-- Known limitations:
--   * RBAC writes are globally serialized.
--   * Current state only.
--   * Incremental maintenance never removes catalogue rows (a role that lost
--     all assignments stays, empty); rbac.rebuild() removes them, so catalogue
--     counts (rbac.stats()) are canonical only right after a rebuild.

CREATE OR REPLACE FUNCTION rbac._begin_write()
RETURNS void
LANGUAGE plpgsql
AS $$
BEGIN
    IF current_setting('transaction_isolation') <> 'read committed' THEN
        RAISE EXCEPTION 'rbac writes require READ COMMITTED isolation (current: %)',
                        current_setting('transaction_isolation')
            USING ERRCODE = 'invalid_transaction_state';
    END IF;
    -- Serialize all RBAC maintainers until commit (key: an arbitrary int8 constant for 'rbac').
    PERFORM pg_advisory_xact_lock(7262330180120473136);
END;
$$;


CREATE OR REPLACE FUNCTION rbac.grant_tuple(p_object_type text, p_object_id bigint, p_relation text,
                                            p_subject_type text, p_subject_id bigint,
                                            p_subject_relation text DEFAULT NULL)
RETURNS TABLE (tuples_inserted integer, tuples_revoked integer, rbac_inserted bigint, rbac_deleted bigint)
LANGUAGE plpgsql
AS $$
DECLARE
    v_tuples integer;
    v_edge   record;
    v_n      bigint;
    v_ins    bigint := 0;
BEGIN
    PERFORM rbac._begin_write();
    v_tuples := public.tuple_grant(p_object_type, p_object_id, p_relation,
                                   p_subject_type, p_subject_id, p_subject_relation);
    IF v_tuples = 0 THEN
        RETURN QUERY SELECT 0, 0, 0::bigint, 0::bigint;
        RETURN;
    END IF;
    -- Incremental insertion per edge N -> M (010_graph.sql, GRANT); ancestors in the NEW graph,
    -- users and roles of M from the stored assignments.
    FOR v_edge IN
        SELECT e.from_type, e.from_id, e.from_rel, e.to_type, e.to_id, e.to_rel
          FROM rbac._tuple_edges(p_object_type, p_object_id, p_relation,
                                 p_subject_type, p_subject_id, p_subject_relation) AS e
    LOOP
        -- user_roles: every group reaching N gains the users of M.
        INSERT INTO rbac.roles (role_kind, source_id)
        SELECT DISTINCT 'group', a.node_id
          FROM rbac._ancestors(v_edge.from_type, v_edge.from_id, v_edge.from_rel) AS a
         WHERE a.node_type = 'group'
        ON CONFLICT DO NOTHING;
        INSERT INTO rbac.user_roles (user_id, role_id)
        SELECT DISTINCT u.user_id, r.role_id
          FROM rbac._ancestors(v_edge.from_type, v_edge.from_id, v_edge.from_rel) AS a
          JOIN rbac.roles AS r ON r.role_kind = 'group' AND r.source_id = a.node_id
         CROSS JOIN rbac._users_of(v_edge.to_type, v_edge.to_id, v_edge.to_rel) AS u
         WHERE a.node_type = 'group'
        ON CONFLICT DO NOTHING;
        GET DIAGNOSTICS v_n = ROW_COUNT;
        v_ins := v_ins + v_n;

        -- role_permissions: every object node reaching N without a group gains the roles of M.
        IF v_edge.from_type <> 'group'
           AND EXISTS (SELECT 1 FROM rbac._roles_of(v_edge.to_type, v_edge.to_id, v_edge.to_rel)) THEN
            WITH new_roles AS (
                INSERT INTO rbac.roles (role_kind, source_id)
                SELECT t.role_kind, t.source_id
                  FROM rbac._roles_of(v_edge.to_type, v_edge.to_id, v_edge.to_rel) AS t
                ON CONFLICT DO NOTHING
                RETURNING role_id, role_kind, source_id
            )
            INSERT INTO rbac.user_roles (user_id, role_id)      -- a new singleton role: its user
            SELECT r.source_id, r.role_id FROM new_roles AS r WHERE r.role_kind = 'user'
            ON CONFLICT DO NOTHING;
            GET DIAGNOSTICS v_n = ROW_COUNT;
            v_ins := v_ins + v_n;

            INSERT INTO rbac.permissions (action, object_type, object_id)
            SELECT o.action, o.object_type, o.object_id
              FROM rbac._object_ancestors(v_edge.from_type, v_edge.from_id, v_edge.from_rel) AS o
            ON CONFLICT DO NOTHING;
            INSERT INTO rbac.role_permissions (role_id, permission_id)
            SELECT DISTINCT r.role_id, p.permission_id
              FROM rbac._object_ancestors(v_edge.from_type, v_edge.from_id, v_edge.from_rel) AS o
              JOIN rbac.permissions AS p
                ON p.object_type = o.object_type AND p.object_id = o.object_id AND p.action = o.action
             CROSS JOIN rbac._roles_of(v_edge.to_type, v_edge.to_id, v_edge.to_rel) AS t
              JOIN rbac.roles AS r ON r.role_kind = t.role_kind AND r.source_id = t.source_id
            ON CONFLICT DO NOTHING;
            GET DIAGNOSTICS v_n = ROW_COUNT;
            v_ins := v_ins + v_n;
        END IF;
    END LOOP;
    RETURN QUERY SELECT v_tuples, 0, v_ins, 0::bigint;
END;
$$;


CREATE OR REPLACE FUNCTION rbac.revoke_tuple(p_object_type text, p_object_id bigint, p_relation text,
                                             p_subject_type text, p_subject_id bigint,
                                             p_subject_relation text DEFAULT NULL)
RETURNS TABLE (tuples_inserted integer, tuples_revoked integer, rbac_inserted bigint, rbac_deleted bigint)
LANGUAGE plpgsql
AS $$
DECLARE
    v_tuples integer;
    v_apply  record;
BEGIN
    PERFORM rbac._begin_write();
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
    -- Affected sets and candidates in the OLD graph (reachability only shrinks), then revoke.
    PERFORM rbac._scratch_reset();
    PERFORM rbac._collect_affected(p_object_type, p_object_id, p_relation,
                                   p_subject_type, p_subject_id, p_subject_relation);
    PERFORM rbac._collect_candidates(p_object_type, p_object_id, p_relation,
                                     p_subject_type, p_subject_id, p_subject_relation);
    v_tuples := public.tuple_revoke(p_object_type, p_object_id, p_relation,
                                    p_subject_type, p_subject_id, p_subject_relation);
    -- Re-check only the candidates on the NEW graph (010_graph.sql, REVOKE).
    PERFORM rbac._scratch_analyze('affected');
    PERFORM rbac._fill_desired_rp();
    SELECT a.deleted INTO v_apply FROM rbac._apply_revoke() AS a;
    RETURN QUERY SELECT 0, v_tuples, 0::bigint, v_apply.deleted;
END;
$$;


CREATE OR REPLACE FUNCTION rbac.add_member(p_group_id bigint, p_subject_type text, p_subject_id bigint,
                                           p_subject_relation text DEFAULT NULL)
RETURNS TABLE (tuples_inserted integer, tuples_revoked integer, rbac_inserted bigint, rbac_deleted bigint)
LANGUAGE sql
AS $$
    SELECT g.tuples_inserted, g.tuples_revoked, g.rbac_inserted, g.rbac_deleted
      FROM rbac.grant_tuple('group', p_group_id, 'member', p_subject_type, p_subject_id, p_subject_relation) AS g
$$;


CREATE OR REPLACE FUNCTION rbac.remove_member(p_group_id bigint, p_subject_type text, p_subject_id bigint,
                                              p_subject_relation text DEFAULT NULL)
RETURNS TABLE (tuples_inserted integer, tuples_revoked integer, rbac_inserted bigint, rbac_deleted bigint)
LANGUAGE sql
AS $$
    SELECT r.tuples_inserted, r.tuples_revoked, r.rbac_inserted, r.rbac_deleted
      FROM rbac.revoke_tuple('group', p_group_id, 'member', p_subject_type, p_subject_id, p_subject_relation) AS r
$$;


-- Move: grant the new parent first, then revoke every other active parent
-- (as in Strategy B, so permissions held through both parents are not churned).
-- Counts are summed over the steps.
CREATE OR REPLACE FUNCTION rbac.move_object(p_object_type text, p_object_id bigint, p_new_parent_id bigint)
RETURNS TABLE (tuples_inserted integer, tuples_revoked integer, rbac_inserted bigint, rbac_deleted bigint)
LANGUAGE plpgsql
AS $$
DECLARE
    v_old record;
    v_g   record;
    v_r   record;
    v_ti  integer := 0;
    v_tr  integer := 0;
    v_ri  bigint := 0;
    v_rd  bigint := 0;
BEGIN
    PERFORM rbac._begin_write();
    PERFORM public.lock_object(p_object_type, p_object_id);   -- serialize moves of this object

    SELECT g.tuples_inserted, g.rbac_inserted, g.rbac_deleted INTO v_g
      FROM rbac.grant_tuple(p_object_type, p_object_id, 'parent', 'folder', p_new_parent_id, NULL) AS g;
    v_ti := v_g.tuples_inserted;
    v_ri := v_g.rbac_inserted;
    v_rd := v_g.rbac_deleted;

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
        SELECT r.tuples_revoked, r.rbac_inserted, r.rbac_deleted INTO v_r
          FROM rbac.revoke_tuple(p_object_type, p_object_id, 'parent',
                                 v_old.subject_type, v_old.subject_id, v_old.subject_relation) AS r;
        v_tr := v_tr + v_r.tuples_revoked;
        v_ri := v_ri + v_r.rbac_inserted;
        v_rd := v_rd + v_r.rbac_deleted;
    END LOOP;

    RETURN QUERY SELECT v_ti, v_tr, v_ri, v_rd;
END;
$$;


-- Full recomputation (CLAUDE.md 4.6 mapping): make every assignment equal to
-- the mapping of the current tuples, by difference (MVCC-safe, no TRUNCATE).
-- Also removes any non-self row of a singleton role and every unused
-- catalogue row (roles, permissions), so the result is canonical. Used after
-- bulk loads, before reading the expressiveness metric, and by tests.
-- Returns the assignment rows deleted and inserted.
-- Not batched: the RBAC assignments are much smaller than Strategy B's
-- closure (one row per role and permission, not per user and permission).
CREATE OR REPLACE FUNCTION rbac.rebuild(OUT deleted bigint, OUT inserted bigint)
LANGUAGE plpgsql
AS $$
DECLARE
    v_apply record;
    v_n     bigint;
BEGIN
    PERFORM rbac._begin_write();
    PERFORM rbac._scratch_reset();
    PERFORM rbac._collect_all();
    PERFORM rbac._fill_desired();
    SELECT a.inserted, a.deleted INTO v_apply FROM rbac._apply_desired() AS a;
    inserted := v_apply.inserted;
    deleted := v_apply.deleted;

    -- A singleton role holds exactly its own user.
    DELETE FROM rbac.user_roles AS ur
     USING rbac.roles AS r
     WHERE r.role_id = ur.role_id AND r.role_kind = 'user' AND ur.user_id <> r.source_id;
    GET DIAGNOSTICS v_n = ROW_COUNT;
    deleted := deleted + v_n;

    -- Canonical catalogue (incremental maintenance never deletes catalogue rows):
    -- drop singleton roles that hold no permission (with their self-assignment),
    -- roles left with no assignment at all, and permissions held by no role.
    DELETE FROM rbac.user_roles AS ur
     USING rbac.roles AS r
     WHERE r.role_id = ur.role_id AND r.role_kind = 'user'
       AND NOT EXISTS (SELECT 1 FROM rbac.role_permissions AS rp WHERE rp.role_id = r.role_id);
    GET DIAGNOSTICS v_n = ROW_COUNT;
    deleted := deleted + v_n;
    DELETE FROM rbac.roles AS r
     WHERE NOT EXISTS (SELECT 1 FROM rbac.role_permissions AS rp WHERE rp.role_id = r.role_id)
       AND NOT EXISTS (SELECT 1 FROM rbac.user_roles AS ur WHERE ur.role_id = r.role_id);
    DELETE FROM rbac.permissions AS p
     WHERE NOT EXISTS (SELECT 1 FROM rbac.role_permissions AS rp WHERE rp.permission_id = p.permission_id);

    INSERT INTO rbac.user_roles (user_id, role_id)
    SELECT r.source_id, r.role_id FROM rbac.roles AS r WHERE r.role_kind = 'user'
    ON CONFLICT DO NOTHING;
    GET DIAGNOSTICS v_n = ROW_COUNT;
    inserted := inserted + v_n;
END;
$$;
