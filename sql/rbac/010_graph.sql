-- rbac/010_graph.sql  (repeatable script)
--
-- Strategy C - RBAC0 baseline (CLAUDE.md 4.6). This file: the mapping from
-- the relationship graph to RBAC0 assignments, and the machinery that keeps
-- those assignments equal to the mapping (used by the mutations, rebuild()
-- and diff()).
--
-- GRAPH: the namespace-driven userset graph over the CURRENT tuple state,
-- with the same edge semantics as Strategy A, Strategy B and the oracle.
-- Strategy C keeps its own copies of the edge functions, so it doesn't
-- depend on the other strategies' schemas.
--
-- MAPPING (exact for the union-only model, cycles included):
--   user_roles: user u is assigned to role(g) iff u is reachable from
--       group:g#member (nested groups flattened).
--   role_permissions: role(g) holds permission P (an object node
--       object_type:object_id#action) iff P reaches group:g#member by a path
--       with NO group node in between; the singleton role(u) holds P iff P
--       reaches user u by a path with no group node at all.
--   Proof that check = (user_roles JOIN role_permissions) equals the userset
--   semantics: every path P -> ... -> u either has no group node (a singleton
--   role) or has a first group node K. The prefix P -> K is "no group in
--   between", so role(K) holds P; the suffix K -> u puts u in
--   user_roles(role(K)). Conversely, every assignment pair composes such a
--   path. Folder inheritance (tuple_to_userset) and the editor/owner
--   implications (computed_userset) are thereby expanded into
--   role_permissions; group membership itself is answered from user_roles.
--
-- GRANT (incremental insertion, as Strategy B): for every edge N -> M of the
-- new tuple, insert
--   user_roles:       (u, role(g)) for g a group in ancestors(N), u in users(M);
--   role_permissions: (role, P) for P in _object_ancestors(N) (only when N is
--                     not a group), role in roles(M);
-- where users(M) and roles(M) are read from the STORED assignments
-- (_users_of, _roles_of). Sound: every inserted pair composes a path through
-- the new edge. Complete: on a simple path through the LAST new edge, the
-- suffix M -> ... uses only old edges, so the stored assignments answer it;
-- the prefix ... -> N is found in the new graph.
--
-- REVOKE (scoped delete-and-recheck, as Strategy B's revoke): a tuple
-- contributes edges N -> M (_tuple_edges). A lost assignment must have used a
-- removed edge, so the only candidates are
--   * user_roles (u, g): g a group reaching N (any path), u in users(M);
--   * role_permissions (P, role): P an object node reaching N by a path with no
--     group node, role in roles(M) (nothing when N is itself a group node,
--     because permission paths stop at the first group);
-- with users(M) and roles(M) read from the stored assignments before the
-- revoke. After revoking, each candidate is re-checked on the new graph (a
-- walk over the group's userset nodes plus an index probe for the candidate
-- users' direct tuples; the object-node walk for permissions) and deleted if it
-- no longer holds. A revocation never inserts. Phase 6 review: the previous
-- version recomputed the WHOLE membership of every affected group and every
-- role of every affected permission; this one examines only the candidates,
-- like Strategy B.
-- The affected sets are computed before revoking (reachability only shrinks).
-- With the configured namespace every tuple contributes at most one edge, and
-- a path reaching N never uses N's own outgoing edge, so computing them after
-- would give the same sets (a planted "after the revoke" variant passed every
-- test); computing them first stays correct for tuples contributing several
-- edges. The affected parts are recomputed from the tuples (pg_temp.rbac_*)
-- and the stored assignments are made equal to them (EXCEPT-based delete, then
-- insert). Because each affected part is recomputed from scratch, cycles need
-- no special handling; there is no path counting. rebuild() uses the same
-- machinery over every group and every object node.
--
-- Known limitations:
--   * Current state only; historical checks are served by Strategy A.
--   * Union-only rewrites (no intersection/exclusion).
--   * Groups are assumed to have exactly one relation, member (true for the
--     configured namespace); the role of a group stands for group#member.
--   * Writes that bypass the rbac mutation functions leave the assignments
--     stale until rbac.rebuild().

-- Outgoing edges of a userset node (current state). next_rel IS NULL marks a user leaf.
CREATE OR REPLACE FUNCTION rbac._edges(p_type text, p_id bigint, p_rel text)
RETURNS TABLE (next_type text, next_id bigint, next_rel text)
LANGUAGE sql
STABLE
AS $$
    -- this: active direct tuples; user leaves and usersets (bare non-user subjects dropped)
    SELECT t.subject_type, t.subject_id, t.subject_relation
      FROM public.namespace_rewrites AS w
      JOIN public.relationship_tuples AS t
        ON t.object_type = w.object_type AND t.object_id = p_id AND t.relation = w.relation
     WHERE w.object_type = p_type AND w.relation = p_rel AND w.rewrite_kind = 'this'
       AND (t.subject_relation IS NOT NULL OR t.subject_type = 'user')
       AND t.valid_to IS NULL
    UNION ALL
    -- computed_userset: another relation on the same object
    SELECT p_type, p_id, w.computed_relation
      FROM public.namespace_rewrites AS w
     WHERE w.object_type = p_type AND w.relation = p_rel AND w.rewrite_kind = 'computed_userset'
    UNION ALL
    -- tuple_to_userset: direct tupleset tuples naming objects, target defines ttu_relation
    SELECT t.subject_type, t.subject_id, w.ttu_relation
      FROM public.namespace_rewrites AS w
      JOIN public.relationship_tuples AS t
        ON t.object_type = w.object_type AND t.object_id = p_id AND t.relation = w.tupleset_relation
      JOIN public.namespace_relations AS nr
        ON nr.object_type = t.subject_type AND nr.relation = w.ttu_relation
     WHERE w.object_type = p_type AND w.relation = p_rel AND w.rewrite_kind = 'tuple_to_userset'
       AND t.subject_relation IS NULL
       AND t.valid_to IS NULL
$$;


-- Incoming edges of a node (exact inverse of _edges; p_rel IS NULL = user leaf).
CREATE OR REPLACE FUNCTION rbac._reverse_edges(p_type text, p_id bigint, p_rel text)
RETURNS TABLE (prev_type text, prev_id bigint, prev_rel text)
LANGUAGE sql
STABLE
AS $$
    -- inverse of this
    SELECT t.object_type, t.object_id, t.relation
      FROM public.relationship_tuples AS t
      JOIN public.namespace_rewrites AS w
        ON w.object_type = t.object_type AND w.relation = t.relation AND w.rewrite_kind = 'this'
     WHERE t.subject_type = p_type
       AND t.subject_id = p_id
       AND ((p_rel IS NULL AND t.subject_relation IS NULL AND p_type = 'user') OR t.subject_relation = p_rel)
       AND t.valid_to IS NULL
    UNION ALL
    -- inverse of computed_userset
    SELECT p_type, p_id, w.relation
      FROM public.namespace_rewrites AS w
     WHERE w.object_type = p_type AND w.computed_relation = p_rel AND w.rewrite_kind = 'computed_userset'
    UNION ALL
    -- inverse of tuple_to_userset
    SELECT t.object_type, t.object_id, w.relation
      FROM public.namespace_rewrites AS w
      JOIN public.relationship_tuples AS t
        ON t.object_type = w.object_type AND t.relation = w.tupleset_relation
     WHERE w.rewrite_kind = 'tuple_to_userset'
       AND w.ttu_relation = p_rel
       AND t.subject_type = p_type
       AND t.subject_id = p_id
       AND t.subject_relation IS NULL
       AND t.valid_to IS NULL
$$;


-- The graph edges contributed by ONE tuple under the namespace rules (whether
-- or not it is currently active). to_rel IS NULL marks a user leaf.
CREATE OR REPLACE FUNCTION rbac._tuple_edges(p_object_type text, p_object_id bigint, p_relation text,
                                             p_subject_type text, p_subject_id bigint, p_subject_relation text)
RETURNS TABLE (from_type text, from_id bigint, from_rel text, to_type text, to_id bigint, to_rel text)
LANGUAGE sql
STABLE
AS $$
    -- as a `this` tuple of its own userset
    SELECT p_object_type, p_object_id, p_relation, p_subject_type, p_subject_id, p_subject_relation
      FROM public.namespace_rewrites AS w
     WHERE w.object_type = p_object_type
       AND w.relation = p_relation
       AND w.rewrite_kind = 'this'
       AND (p_subject_relation IS NOT NULL OR p_subject_type = 'user')
    UNION ALL
    -- as a tupleset tuple of every tuple_to_userset rule that reads its relation
    SELECT p_object_type, p_object_id, w.relation, p_subject_type, p_subject_id, w.ttu_relation
      FROM public.namespace_rewrites AS w
      JOIN public.namespace_relations AS nr
        ON nr.object_type = p_subject_type AND nr.relation = w.ttu_relation
     WHERE w.object_type = p_object_type
       AND w.tupleset_relation = p_relation
       AND w.rewrite_kind = 'tuple_to_userset'
       AND p_subject_relation IS NULL
$$;


-- Every node whose userset includes the given node's, including itself
-- (reverse reachability, unbounded; UNION on nodes stops cycles).
CREATE OR REPLACE FUNCTION rbac._ancestors(p_type text, p_id bigint, p_rel text)
RETURNS TABLE (node_type text, node_id bigint, node_rel text)
LANGUAGE sql
STABLE
AS $$
    WITH RECURSIVE anc (node_type, node_id, node_rel) AS (
        SELECT p_type::text, p_id::bigint, p_rel::text
        UNION
        SELECT e.prev_type::text, e.prev_id::bigint, e.prev_rel::text
          FROM anc AS a
          CROSS JOIN LATERAL rbac._reverse_edges(a.node_type, a.node_id, a.node_rel) AS e
    )
    SELECT anc.node_type, anc.node_id, anc.node_rel FROM anc
$$;


-- Object nodes whose userset includes the given (non-group) node's by a path
-- with no group node, including itself: the permissions whose roles can
-- change when an edge leaving this node changes.
CREATE OR REPLACE FUNCTION rbac._object_ancestors(p_type text, p_id bigint, p_rel text)
RETURNS TABLE (object_type text, object_id bigint, action text)
LANGUAGE sql
STABLE
AS $$
    WITH RECURSIVE anc (node_type, node_id, node_rel) AS (
        SELECT p_type::text, p_id::bigint, p_rel::text
         WHERE p_type <> 'group'
        UNION
        SELECT r.prev_type::text, r.prev_id::bigint, r.prev_rel::text
          FROM anc AS a
         CROSS JOIN LATERAL rbac._reverse_edges(a.node_type, a.node_id, a.node_rel) AS r
         WHERE r.prev_type <> 'group'
    )
    SELECT anc.node_type, anc.node_id, anc.node_rel FROM anc
$$;


-- Users of a node according to the STORED RBAC assignments (exact, by the
-- MAPPING): a user leaf is itself; a group's users are its role's flattened
-- membership; an object node's users are the users of the roles holding it.
CREATE OR REPLACE FUNCTION rbac._users_of(p_type text, p_id bigint, p_rel text)
RETURNS TABLE (user_id bigint)
LANGUAGE sql
STABLE
AS $$
    SELECT p_id WHERE p_rel IS NULL AND p_type = 'user'
    UNION
    SELECT ur.user_id
      FROM rbac.roles AS r
      JOIN rbac.user_roles AS ur ON ur.role_id = r.role_id
     WHERE p_type = 'group' AND r.role_kind = 'group' AND r.source_id = p_id
    UNION
    SELECT ur.user_id
      FROM rbac.permissions AS p
      JOIN rbac.role_permissions AS rp ON rp.permission_id = p.permission_id
      JOIN rbac.user_roles AS ur ON ur.role_id = rp.role_id
     WHERE p_type NOT IN ('group', 'user')
       AND p.object_type = p_type AND p.object_id = p_id AND p.action = p_rel
$$;


-- First roles (by source) reached from a node, according to the STORED
-- assignments: a user leaf is its singleton role, a group node its group role,
-- an object node the roles holding it as a permission.
CREATE OR REPLACE FUNCTION rbac._roles_of(p_type text, p_id bigint, p_rel text)
RETURNS TABLE (role_kind text, source_id bigint)
LANGUAGE sql
STABLE
AS $$
    SELECT 'user'::text, p_id WHERE p_rel IS NULL AND p_type = 'user'
    UNION
    SELECT 'group'::text, p_id WHERE p_type = 'group'
    UNION
    SELECT r.role_kind, r.source_id
      FROM rbac.permissions AS p
      JOIN rbac.role_permissions AS rp ON rp.permission_id = p.permission_id
      JOIN rbac.roles AS r ON r.role_id = rp.role_id
     WHERE p_type NOT IN ('group', 'user')
       AND p.object_type = p_type AND p.object_id = p_id AND p.action = p_rel
$$;


-- Session scratch tables for maintenance, rebuild() and diff(). Created on
-- first use in a session; emptied at the start of every use. Not ON COMMIT
-- DELETE ROWS: the commit-time truncate cost ~5 ms per transaction in Phase 4
-- measurements. DELETE while small (no catalog write); TRUNCATE once larger
-- than 8 MB (autovacuum never processes temp tables).
CREATE OR REPLACE FUNCTION rbac._scratch_reset()
RETURNS void
LANGUAGE plpgsql
AS $$
BEGIN
    IF to_regclass('pg_temp.rbac_cand_users') IS NULL THEN
        -- revoke candidates: users of the removed edges' targets (old stored state)
        CREATE TEMP TABLE rbac_cand_users (user_id bigint NOT NULL PRIMARY KEY);
        -- revoke candidates: roles of the removed edges' targets (old stored state)
        CREATE TEMP TABLE rbac_cand_roles (role_kind text NOT NULL, source_id bigint NOT NULL,
                                           PRIMARY KEY (role_kind, source_id));
    END IF;
    IF to_regclass('pg_temp.rbac_groups') IS NULL THEN
        -- groups whose flattened membership must be recomputed
        CREATE TEMP TABLE rbac_groups (group_id bigint NOT NULL PRIMARY KEY);
        -- object nodes (permissions) whose roles must be recomputed
        CREATE TEMP TABLE rbac_nodes (object_type text NOT NULL, object_id bigint NOT NULL, action text NOT NULL,
                                      PRIMARY KEY (object_type, object_id, action));
        -- desired flattened membership of rbac_groups
        CREATE TEMP TABLE rbac_ur (group_id bigint NOT NULL, user_id bigint NOT NULL);
        -- desired roles (by source) of every node in rbac_nodes
        CREATE TEMP TABLE rbac_rp (object_type text NOT NULL, object_id bigint NOT NULL, action text NOT NULL,
                                   role_kind text NOT NULL, source_id bigint NOT NULL);
    ELSIF pg_total_relation_size('pg_temp.rbac_groups') + pg_total_relation_size('pg_temp.rbac_nodes')
        + pg_total_relation_size('pg_temp.rbac_ur') + pg_total_relation_size('pg_temp.rbac_rp')
        + pg_total_relation_size('pg_temp.rbac_cand_users') + pg_total_relation_size('pg_temp.rbac_cand_roles')
        > 8 * 1024 * 1024 THEN
        TRUNCATE pg_temp.rbac_groups, pg_temp.rbac_nodes, pg_temp.rbac_ur, pg_temp.rbac_rp,
                 pg_temp.rbac_cand_users, pg_temp.rbac_cand_roles;
    ELSE
        DELETE FROM pg_temp.rbac_groups;
        DELETE FROM pg_temp.rbac_nodes;
        DELETE FROM pg_temp.rbac_ur;
        DELETE FROM pg_temp.rbac_rp;
        DELETE FROM pg_temp.rbac_cand_users;
        DELETE FROM pg_temp.rbac_cand_roles;
    END IF;
END;
$$;


-- Affected sets of one tuple in the CURRENT graph (see MAINTENANCE): adds to
-- pg_temp.rbac_groups and pg_temp.rbac_nodes.
CREATE OR REPLACE FUNCTION rbac._collect_affected(p_object_type text, p_object_id bigint, p_relation text,
                                                  p_subject_type text, p_subject_id bigint,
                                                  p_subject_relation text)
RETURNS void
LANGUAGE plpgsql
AS $$
BEGIN
    -- groups whose member userset reaches a source node of the tuple's edges
    INSERT INTO pg_temp.rbac_groups (group_id)
    SELECT DISTINCT a.node_id
      FROM rbac._tuple_edges(p_object_type, p_object_id, p_relation,
                             p_subject_type, p_subject_id, p_subject_relation) AS e
     CROSS JOIN LATERAL rbac._ancestors(e.from_type, e.from_id, e.from_rel) AS a
     WHERE a.node_type = 'group'
    ON CONFLICT DO NOTHING;

    -- object nodes reaching a non-group source node without passing a group
    INSERT INTO pg_temp.rbac_nodes (object_type, object_id, action)
    SELECT DISTINCT o.object_type, o.object_id, o.action
      FROM rbac._tuple_edges(p_object_type, p_object_id, p_relation,
                             p_subject_type, p_subject_id, p_subject_relation) AS e
     CROSS JOIN LATERAL rbac._object_ancestors(e.from_type, e.from_id, e.from_rel) AS o
    ON CONFLICT DO NOTHING;
END;
$$;


-- Every group and every object node (for rebuild() and diff()).
-- (plpgsql: a SQL-language body would be validated before the temp tables exist)
CREATE OR REPLACE FUNCTION rbac._collect_all()
RETURNS void
LANGUAGE plpgsql
AS $$
BEGIN
    INSERT INTO pg_temp.rbac_groups (group_id)
    SELECT g.group_id FROM public.groups AS g;

    INSERT INTO pg_temp.rbac_nodes (object_type, object_id, action)
    SELECT o.object_type, o.object_id, nr.relation
      FROM public.objects AS o
      JOIN public.namespace_relations AS nr ON nr.object_type = o.object_type;
END;
$$;


-- ANALYZE the scratch tables once they are large enough for plan choice to matter.
CREATE OR REPLACE FUNCTION rbac._scratch_analyze(p_stage text)
RETURNS void
LANGUAGE plpgsql
AS $$
BEGIN
    IF p_stage = 'affected' THEN
        IF (SELECT count(*) FROM pg_temp.rbac_nodes) >= 1000 THEN ANALYZE pg_temp.rbac_nodes; END IF;
        IF (SELECT count(*) FROM pg_temp.rbac_groups) >= 1000 THEN ANALYZE pg_temp.rbac_groups; END IF;
    ELSE
        IF (SELECT count(*) FROM pg_temp.rbac_rp) >= 1000 THEN ANALYZE pg_temp.rbac_rp; END IF;
        IF (SELECT count(*) FROM pg_temp.rbac_ur) >= 1000 THEN ANALYZE pg_temp.rbac_ur; END IF;
    END IF;
END;
$$;


-- Recompute the desired assignments of the affected sets into
-- pg_temp.rbac_ur and pg_temp.rbac_rp (the MAPPING, current graph).
CREATE OR REPLACE FUNCTION rbac._fill_desired()
RETURNS void
LANGUAGE plpgsql
AS $$
BEGIN
    PERFORM rbac._scratch_analyze('affected');
    PERFORM rbac._fill_desired_ur();
    PERFORM rbac._fill_desired_rp();
    PERFORM rbac._scratch_analyze('desired');
END;
$$;


-- Desired flattened membership of every group in pg_temp.rbac_groups (full recomputation).
CREATE OR REPLACE FUNCTION rbac._fill_desired_ur()
RETURNS void
LANGUAGE plpgsql
AS $$
BEGIN
    -- Flattened membership: users reachable from group:g#member over any edges.
    INSERT INTO pg_temp.rbac_ur (group_id, user_id)
    WITH RECURSIVE walk (group_id, node_type, node_id, node_rel) AS (
        SELECT g.group_id, 'group'::text, g.group_id, 'member'::text
          FROM pg_temp.rbac_groups AS g
        UNION
        SELECT w.group_id, e.next_type, e.next_id, e.next_rel
          FROM walk AS w
         CROSS JOIN LATERAL rbac._edges(w.node_type, w.node_id, w.node_rel) AS e
         WHERE w.node_rel IS NOT NULL                    -- user leaves have no edges
    )
    SELECT DISTINCT w.group_id, w.node_id
      FROM walk AS w
     WHERE w.node_rel IS NULL;
END;
$$;


-- Desired roles of every node in pg_temp.rbac_nodes.
CREATE OR REPLACE FUNCTION rbac._fill_desired_rp()
RETURNS void
LANGUAGE plpgsql
AS $$
BEGIN
    -- Roles of a permission: walk from the object node through object nodes
    -- only; the first group node reached is a group role, a user leaf reached
    -- without any group is that user's singleton role.
    INSERT INTO pg_temp.rbac_rp (object_type, object_id, action, role_kind, source_id)
    WITH RECURSIVE walk (src_type, src_id, src_rel, node_type, node_id, node_rel) AS (
        SELECT n.object_type, n.object_id, n.action, n.object_type, n.object_id, n.action
          FROM pg_temp.rbac_nodes AS n
        UNION
        SELECT w.src_type, w.src_id, w.src_rel, e.next_type, e.next_id, e.next_rel
          FROM walk AS w
         CROSS JOIN LATERAL rbac._edges(w.node_type, w.node_id, w.node_rel) AS e
         WHERE w.node_rel IS NOT NULL                    -- not a user leaf
           AND w.node_type <> 'group'                    -- stop at the first group
    )
    SELECT DISTINCT w.src_type, w.src_id, w.src_rel,
           CASE WHEN w.node_rel IS NULL THEN 'user' ELSE 'group' END,
           w.node_id
      FROM walk AS w
     WHERE w.node_rel IS NULL OR w.node_type = 'group';
END;
$$;


-- Revoke candidates of one tuple in the OLD graph (see REVOKE): the users and
-- the roles of every edge target M, read from the stored assignments.
CREATE OR REPLACE FUNCTION rbac._collect_candidates(p_object_type text, p_object_id bigint, p_relation text,
                                                    p_subject_type text, p_subject_id bigint,
                                                    p_subject_relation text)
RETURNS void
LANGUAGE plpgsql
AS $$
BEGIN
    INSERT INTO pg_temp.rbac_cand_users (user_id)
    SELECT DISTINCT u.user_id
      FROM rbac._tuple_edges(p_object_type, p_object_id, p_relation,
                             p_subject_type, p_subject_id, p_subject_relation) AS e
     CROSS JOIN LATERAL rbac._users_of(e.to_type, e.to_id, e.to_rel) AS u
    ON CONFLICT DO NOTHING;
    INSERT INTO pg_temp.rbac_cand_roles (role_kind, source_id)
    SELECT DISTINCT r.role_kind, r.source_id
      FROM rbac._tuple_edges(p_object_type, p_object_id, p_relation,
                             p_subject_type, p_subject_id, p_subject_relation) AS e
     CROSS JOIN LATERAL rbac._roles_of(e.to_type, e.to_id, e.to_rel) AS r
    ON CONFLICT DO NOTHING;
END;
$$;


-- Scoped revocation (NEW graph): delete the candidate assignments that no
-- longer hold. Only pairs (affected group, candidate user) and (affected
-- permission, candidate role) are examined. Returns rows deleted.
CREATE OR REPLACE FUNCTION rbac._apply_revoke(OUT deleted bigint)
LANGUAGE plpgsql
AS $$
DECLARE
    v_n bigint;
BEGIN
    deleted := 0;
    -- user_roles: (u, g) holds iff some USERSET node reachable from g#member has a direct
    -- `this` tuple naming user u. The walk visits userset nodes only (no user leaves);
    -- candidate users are then matched by an index probe on their direct tuples.
    DELETE FROM rbac.user_roles AS ur
     USING (SELECT s.user_id, s.role_id
              FROM pg_temp.rbac_groups AS g
              JOIN rbac.roles AS r ON r.role_kind = 'group' AND r.source_id = g.group_id
              JOIN rbac.user_roles AS s ON s.role_id = r.role_id
              JOIN pg_temp.rbac_cand_users AS c ON c.user_id = s.user_id
            EXCEPT
            SELECT v.user_id, r.role_id
              FROM (WITH RECURSIVE walk (group_id, node_type, node_id, node_rel) AS (
                        SELECT g.group_id, 'group'::text, g.group_id, 'member'::text
                          FROM pg_temp.rbac_groups AS g
                        UNION
                        SELECT w.group_id, e.next_type, e.next_id, e.next_rel
                          FROM walk AS w
                         CROSS JOIN LATERAL rbac._edges(w.node_type, w.node_id, w.node_rel) AS e
                         WHERE e.next_rel IS NOT NULL          -- usersets only
                    )
                    SELECT DISTINCT w.group_id, t.subject_id AS user_id
                      FROM walk AS w
                      JOIN public.namespace_rewrites AS nw
                        ON nw.object_type = w.node_type AND nw.relation = w.node_rel AND nw.rewrite_kind = 'this'
                      JOIN pg_temp.rbac_cand_users AS c ON true
                      JOIN public.relationship_tuples AS t
                        ON t.object_type = w.node_type AND t.object_id = w.node_id AND t.relation = w.node_rel
                       AND t.subject_type = 'user' AND t.subject_id = c.user_id
                       AND t.subject_relation IS NULL AND t.valid_to IS NULL) AS v
              JOIN rbac.roles AS r ON r.role_kind = 'group' AND r.source_id = v.group_id) AS x
     WHERE ur.user_id = x.user_id
       AND ur.role_id = x.role_id;
    GET DIAGNOSTICS v_n = ROW_COUNT;
    deleted := deleted + v_n;

    -- role_permissions: candidate roles of affected permissions that are no longer first terminals.
    DELETE FROM rbac.role_permissions AS rp
     USING (SELECT s.role_id, s.permission_id
              FROM pg_temp.rbac_nodes AS n
              JOIN rbac.permissions AS p
                ON p.object_type = n.object_type AND p.object_id = n.object_id AND p.action = n.action
              JOIN rbac.role_permissions AS s ON s.permission_id = p.permission_id
              JOIN rbac.roles AS r ON r.role_id = s.role_id
              JOIN pg_temp.rbac_cand_roles AS c ON c.role_kind = r.role_kind AND c.source_id = r.source_id
            EXCEPT
            SELECT r.role_id, p.permission_id
              FROM pg_temp.rbac_rp AS d
              JOIN rbac.roles AS r ON r.role_kind = d.role_kind AND r.source_id = d.source_id
              JOIN rbac.permissions AS p
                ON p.object_type = d.object_type AND p.object_id = d.object_id AND p.action = d.action) AS x
     WHERE rp.role_id = x.role_id
       AND rp.permission_id = x.permission_id;
    GET DIAGNOSTICS v_n = ROW_COUNT;
    deleted := deleted + v_n;
END;
$$;


-- Make the stored assignments of the affected sets equal to the desired ones.
-- Creates missing roles (a new singleton role also gets its self-assignment)
-- and permissions. Returns the assignment rows inserted and deleted
-- (user_roles + role_permissions); catalogue rows are not counted.
CREATE OR REPLACE FUNCTION rbac._apply_desired(OUT inserted bigint, OUT deleted bigint)
LANGUAGE plpgsql
AS $$
DECLARE
    v_n bigint;
BEGIN
    inserted := 0;
    deleted := 0;

    -- Catalogue: a role for every affected group and every desired role source.
    INSERT INTO rbac.roles (role_kind, source_id)
    SELECT 'group', g.group_id FROM pg_temp.rbac_groups AS g
    ON CONFLICT DO NOTHING;
    WITH new_roles AS (
        INSERT INTO rbac.roles (role_kind, source_id)
        SELECT DISTINCT d.role_kind, d.source_id FROM pg_temp.rbac_rp AS d
        ON CONFLICT DO NOTHING
        RETURNING role_id, role_kind, source_id
    )
    INSERT INTO rbac.user_roles (user_id, role_id)          -- singleton role: its user only
    SELECT r.source_id, r.role_id FROM new_roles AS r WHERE r.role_kind = 'user'
    ON CONFLICT DO NOTHING;
    GET DIAGNOSTICS v_n = ROW_COUNT;
    inserted := inserted + v_n;

    INSERT INTO rbac.permissions (action, object_type, object_id)
    SELECT DISTINCT d.action, d.object_type, d.object_id FROM pg_temp.rbac_rp AS d
    ON CONFLICT DO NOTHING;

    -- user_roles of the affected group roles: delete stored minus desired, insert desired.
    DELETE FROM rbac.user_roles AS ur
     USING (SELECT s.user_id, s.role_id
              FROM pg_temp.rbac_groups AS g
              JOIN rbac.roles AS r ON r.role_kind = 'group' AND r.source_id = g.group_id
              JOIN rbac.user_roles AS s ON s.role_id = r.role_id
            EXCEPT
            SELECT d.user_id, r.role_id
              FROM pg_temp.rbac_ur AS d
              JOIN rbac.roles AS r ON r.role_kind = 'group' AND r.source_id = d.group_id) AS x
     WHERE ur.user_id = x.user_id
       AND ur.role_id = x.role_id;
    GET DIAGNOSTICS v_n = ROW_COUNT;
    deleted := deleted + v_n;

    INSERT INTO rbac.user_roles (user_id, role_id)
    SELECT d.user_id, r.role_id
      FROM pg_temp.rbac_ur AS d
      JOIN rbac.roles AS r ON r.role_kind = 'group' AND r.source_id = d.group_id
    ON CONFLICT DO NOTHING;
    GET DIAGNOSTICS v_n = ROW_COUNT;
    inserted := inserted + v_n;

    -- role_permissions of the affected permissions: same pattern.
    DELETE FROM rbac.role_permissions AS rp
     USING (SELECT s.role_id, s.permission_id
              FROM pg_temp.rbac_nodes AS n
              JOIN rbac.permissions AS p
                ON p.object_type = n.object_type AND p.object_id = n.object_id AND p.action = n.action
              JOIN rbac.role_permissions AS s ON s.permission_id = p.permission_id
            EXCEPT
            SELECT r.role_id, p.permission_id
              FROM pg_temp.rbac_rp AS d
              JOIN rbac.roles AS r ON r.role_kind = d.role_kind AND r.source_id = d.source_id
              JOIN rbac.permissions AS p
                ON p.object_type = d.object_type AND p.object_id = d.object_id AND p.action = d.action) AS x
     WHERE rp.role_id = x.role_id
       AND rp.permission_id = x.permission_id;
    GET DIAGNOSTICS v_n = ROW_COUNT;
    deleted := deleted + v_n;

    INSERT INTO rbac.role_permissions (role_id, permission_id)
    SELECT r.role_id, p.permission_id
      FROM pg_temp.rbac_rp AS d
      JOIN rbac.roles AS r ON r.role_kind = d.role_kind AND r.source_id = d.source_id
      JOIN rbac.permissions AS p
        ON p.object_type = d.object_type AND p.object_id = d.object_id AND p.action = d.action
    ON CONFLICT DO NOTHING;
    GET DIAGNOSTICS v_n = ROW_COUNT;
    inserted := inserted + v_n;
END;
$$;


-- Assignments by which the stored RBAC state differs from the full mapping
-- (empty when consistent). kind: 'missing' or 'extra'; the assignment is
-- described by role source, user and permission.
CREATE OR REPLACE FUNCTION rbac.diff()
RETURNS TABLE (kind text, assignment text, role_kind text, source_id bigint, user_id bigint,
               object_type text, object_id bigint, action text)
LANGUAGE plpgsql
AS $$
BEGIN
    PERFORM rbac._scratch_reset();
    PERFORM rbac._collect_all();
    PERFORM rbac._fill_desired();
    RETURN QUERY
    WITH want_ur AS (
        SELECT 'group'::text AS role_kind, d.group_id AS source_id, d.user_id FROM pg_temp.rbac_ur AS d
    ),
    have_ur AS (
        SELECT r.role_kind, r.source_id, ur.user_id
          FROM rbac.user_roles AS ur
          JOIN rbac.roles AS r ON r.role_id = ur.role_id
         WHERE r.role_kind = 'group'
            OR ur.user_id <> r.source_id                -- a singleton role holds only its own user
    ),
    want_rp AS (
        SELECT d.role_kind, d.source_id, d.object_type, d.object_id, d.action FROM pg_temp.rbac_rp AS d
    ),
    have_rp AS (
        SELECT r.role_kind, r.source_id, p.object_type, p.object_id, p.action
          FROM rbac.role_permissions AS rp
          JOIN rbac.roles AS r ON r.role_id = rp.role_id
          JOIN rbac.permissions AS p ON p.permission_id = rp.permission_id
    )
    SELECT 'missing'::text, 'user_role'::text, x.role_kind, x.source_id, x.user_id, NULL::text, NULL::bigint, NULL::text
      FROM (SELECT w.role_kind, w.source_id, w.user_id FROM want_ur AS w
            EXCEPT SELECT h.role_kind, h.source_id, h.user_id FROM have_ur AS h) AS x
    UNION ALL
    SELECT 'extra', 'user_role', x.role_kind, x.source_id, x.user_id, NULL, NULL, NULL
      FROM (SELECT h.role_kind, h.source_id, h.user_id FROM have_ur AS h
            EXCEPT SELECT w.role_kind, w.source_id, w.user_id FROM want_ur AS w) AS x
    UNION ALL
    SELECT 'missing', 'role_permission', x.role_kind, x.source_id, NULL, x.object_type, x.object_id, x.action
      FROM (SELECT w.role_kind, w.source_id, w.object_type, w.object_id, w.action FROM want_rp AS w
            EXCEPT SELECT h.role_kind, h.source_id, h.object_type, h.object_id, h.action FROM have_rp AS h) AS x
    UNION ALL
    SELECT 'extra', 'role_permission', x.role_kind, x.source_id, NULL, x.object_type, x.object_id, x.action
      FROM (SELECT h.role_kind, h.source_id, h.object_type, h.object_id, h.action FROM have_rp AS h
            EXCEPT SELECT w.role_kind, w.source_id, w.object_type, w.object_id, w.action FROM want_rp AS w) AS x
    UNION ALL
    -- every singleton role must hold its own user
    SELECT 'missing', 'user_role', r.role_kind, r.source_id, r.source_id, NULL, NULL, NULL
      FROM rbac.roles AS r
     WHERE r.role_kind = 'user'
       AND NOT EXISTS (SELECT 1 FROM rbac.user_roles AS ur
                        WHERE ur.role_id = r.role_id AND ur.user_id = r.source_id);
END;
$$;


-- Expressiveness metric (CLAUDE.md 4.6): roles and assignments the mapping
-- needs. "In use" counts roles holding at least one permission; a group role
-- without permissions still answers group-membership checks.
CREATE OR REPLACE FUNCTION rbac.stats()
RETURNS TABLE (group_roles bigint, singleton_roles bigint, roles_with_permissions bigint,
               permissions bigint, user_role_assignments bigint, role_permission_assignments bigint)
LANGUAGE sql
STABLE
AS $$
    SELECT (SELECT count(*) FROM rbac.roles AS r WHERE r.role_kind = 'group'),
           (SELECT count(*) FROM rbac.roles AS r WHERE r.role_kind = 'user'),
           (SELECT count(DISTINCT rp.role_id) FROM rbac.role_permissions AS rp),
           (SELECT count(DISTINCT rp.permission_id) FROM rbac.role_permissions AS rp),
           (SELECT count(*) FROM rbac.user_roles),
           (SELECT count(*) FROM rbac.role_permissions)
$$;
