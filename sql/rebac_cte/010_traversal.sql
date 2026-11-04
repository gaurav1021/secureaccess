-- rebac_cte/010_traversal.sql  (repeatable script: re-applied when its checksum changes)
--
-- Strategy A - recursive CTE evaluation at check time (CLAUDE.md 4.4).
-- This file: the generic, namespace-driven graph traversal used by every API
-- function. Nothing about the graph shape is hardcoded: edges are derived from
-- public.namespace_rewrites joined with public.relationship_tuples.
--
-- Graph model (identical to secureaccess/oracle.py):
--   node   = (node_type, node_id, node_rel)       a userset, e.g. (folder, 6, viewer)
--   leaf   = (user, <id>, NULL)                   a concrete user
--   edges out of a node, per rewrite rule of (node_type, node_rel):
--     this              cost 1 -> each active direct tuple's subject:
--                                 user subject without relation -> leaf
--                                 userset subject (#rel)        -> node
--                                 bare non-user subject          -> dropped
--     computed_userset  cost 0 -> (same object, computed_relation)
--     tuple_to_userset  cost 1 -> (target, ttu_relation) for each active direct
--                                 tupleset tuple with subject_relation IS NULL,
--                                 if the target type defines ttu_relation
--   depth of a path = sum of edge costs (number of tuple edges followed).
--
-- Cycle handling (APPROVED DEVIATION from the "path tracking or CYCLE clause"
-- wording of CLAUDE.md 4.4, approved by the user on 2026-11-04):
--   The recursive CTE uses UNION (not UNION ALL) over rows (node, depth).
--   PostgreSQL discards any row equal to a row already produced, so each
--   (node, depth) pair is produced at most once, and depth is bounded by
--   max_depth. Cycles therefore terminate, and the work is polynomial:
--   at most (max_depth + 1) x |reachable usersets| rows. Per-path tracking
--   (CYCLE clause / path arrays) was rejected because the number of paths
--   grows exponentially on diamond-heavy graphs.
--
-- Depth limit: see rebac_cte.max_depth() and 020_api.sql for exactly what
-- happens when it is exceeded.
--
-- Temporal predicate: p_at IS NULL means current state (valid_to IS NULL);
-- otherwise a tuple is active iff valid_from <= p_at < valid_to (NULL = open).

-- Configurable maximum depth: session setting rebac_cte.max_depth, default 32.
--   SET rebac_cte.max_depth = 10;   -- or SET LOCAL inside a transaction
CREATE OR REPLACE FUNCTION rebac_cte.max_depth()
RETURNS integer
LANGUAGE sql
STABLE
AS $$
    SELECT COALESCE(NULLIF(current_setting('rebac_cte.max_depth', true), '')::integer, 32)
$$;


-- Outgoing edges of one userset node. Three union branches, one per rewrite
-- kind. Written as a single SQL statement so the planner can inline it into
-- the recursive CTE below.
CREATE OR REPLACE FUNCTION rebac_cte._edges(p_type text, p_id bigint, p_rel text, p_at timestamptz)
RETURNS TABLE (next_type text, next_id bigint, next_rel text, cost integer)
LANGUAGE sql
STABLE
AS $$
    -- (1) this: active direct tuples on the node; keep user leaves and usersets.
    SELECT t.subject_type, t.subject_id, t.subject_relation, 1
      FROM public.namespace_rewrites AS w
      JOIN public.relationship_tuples AS t
        ON t.object_type = w.object_type
       AND t.object_id = p_id
       AND t.relation = w.relation
     WHERE w.object_type = p_type
       AND w.relation = p_rel
       AND w.rewrite_kind = 'this'
       AND (t.subject_relation IS NOT NULL OR t.subject_type = 'user')
       AND CASE WHEN p_at IS NULL THEN t.valid_to IS NULL
                ELSE t.valid_from <= p_at AND (t.valid_to IS NULL OR p_at < t.valid_to) END
    UNION ALL
    -- (2) computed_userset: another relation on the same object, free hop.
    SELECT p_type, p_id, w.computed_relation, 0
      FROM public.namespace_rewrites AS w
     WHERE w.object_type = p_type
       AND w.relation = p_rel
       AND w.rewrite_kind = 'computed_userset'
    UNION ALL
    -- (3) tuple_to_userset: follow direct tupleset tuples (objects only) and
    --     evaluate ttu_relation on each target whose type defines it.
    SELECT t.subject_type, t.subject_id, w.ttu_relation, 1
      FROM public.namespace_rewrites AS w
      JOIN public.relationship_tuples AS t
        ON t.object_type = w.object_type
       AND t.object_id = p_id
       AND t.relation = w.tupleset_relation
      JOIN public.namespace_relations AS nr
        ON nr.object_type = t.subject_type
       AND nr.relation = w.ttu_relation
     WHERE w.object_type = p_type
       AND w.relation = p_rel
       AND w.rewrite_kind = 'tuple_to_userset'
       AND t.subject_relation IS NULL
       AND CASE WHEN p_at IS NULL THEN t.valid_to IS NULL
                ELSE t.valid_from <= p_at AND (t.valid_to IS NULL OR p_at < t.valid_to) END
$$;


-- Incoming edges of a node (or of a user leaf when p_rel IS NULL): the exact
-- inverse of rebac_cte._edges, used by lookup to search from the user outward.
CREATE OR REPLACE FUNCTION rebac_cte._reverse_edges(p_type text, p_id bigint, p_rel text, p_at timestamptz)
RETURNS TABLE (prev_type text, prev_id bigint, prev_rel text, cost integer)
LANGUAGE sql
STABLE
AS $$
    -- (1) inverse of this: tuples whose subject is this user (bare) or this userset.
    SELECT t.object_type, t.object_id, t.relation, 1
      FROM public.relationship_tuples AS t
      JOIN public.namespace_rewrites AS w
        ON w.object_type = t.object_type
       AND w.relation = t.relation
       AND w.rewrite_kind = 'this'
     WHERE t.subject_type = p_type
       AND t.subject_id = p_id
       AND ((p_rel IS NULL AND t.subject_relation IS NULL AND p_type = 'user')
            OR t.subject_relation = p_rel)
       AND CASE WHEN p_at IS NULL THEN t.valid_to IS NULL
                ELSE t.valid_from <= p_at AND (t.valid_to IS NULL OR p_at < t.valid_to) END
    UNION ALL
    -- (2) inverse of computed_userset: relations on the same object that include p_rel.
    SELECT p_type, p_id, w.relation, 0
      FROM public.namespace_rewrites AS w
     WHERE w.object_type = p_type
       AND w.computed_relation = p_rel
       AND w.rewrite_kind = 'computed_userset'
    UNION ALL
    -- (3) inverse of tuple_to_userset: objects whose tupleset tuple names this
    --     object directly, for rules whose ttu_relation is p_rel.
    SELECT t.object_type, t.object_id, w.relation, 1
      FROM public.namespace_rewrites AS w
      JOIN public.relationship_tuples AS t
        ON t.object_type = w.object_type
       AND t.relation = w.tupleset_relation
     WHERE w.rewrite_kind = 'tuple_to_userset'
       AND w.ttu_relation = p_rel
       AND t.subject_type = p_type
       AND t.subject_id = p_id
       AND t.subject_relation IS NULL
       AND CASE WHEN p_at IS NULL THEN t.valid_to IS NULL
                ELSE t.valid_from <= p_at AND (t.valid_to IS NULL OR p_at < t.valid_to) END
$$;


-- Forward reachability from (p_type, p_id, p_rel): every node and user leaf
-- reachable within p_max_depth, with its MINIMUM depth. Leaves have node_rel NULL.
CREATE OR REPLACE FUNCTION rebac_cte._reach(p_type text, p_id bigint, p_rel text,
                                            p_at timestamptz, p_max_depth integer)
RETURNS TABLE (node_type text, node_id bigint, node_rel text, depth integer)
LANGUAGE sql
STABLE
AS $$
    WITH RECURSIVE walk (node_type, node_id, node_rel, depth) AS (
        SELECT p_type::text, p_id::bigint, p_rel::text, 0::integer
        UNION   -- not UNION ALL: deduplicates (node, depth) rows, which bounds the work on cycles
        SELECT e.next_type::text, e.next_id::bigint, e.next_rel::text, (w.depth + e.cost)::integer
          FROM walk AS w
          CROSS JOIN LATERAL rebac_cte._edges(w.node_type, w.node_id, w.node_rel, p_at) AS e
         WHERE w.node_rel IS NOT NULL               -- user leaves have no outgoing edges
           AND w.depth + e.cost <= p_max_depth      -- hard depth bound
    )
    SELECT walk.node_type, walk.node_id, walk.node_rel, min(walk.depth)::integer
      FROM walk
     GROUP BY walk.node_type, walk.node_id, walk.node_rel
$$;


-- Reverse reachability from user leaf p_user_id: every node from which the
-- user is reachable within p_max_depth, with its minimum depth (= the forward
-- min depth from that node to the user).
CREATE OR REPLACE FUNCTION rebac_cte._reach_reverse(p_user_id bigint, p_at timestamptz, p_max_depth integer)
RETURNS TABLE (node_type text, node_id bigint, node_rel text, depth integer)
LANGUAGE sql
STABLE
AS $$
    WITH RECURSIVE walk (node_type, node_id, node_rel, depth) AS (
        SELECT 'user'::text, p_user_id::bigint, NULL::text, 0::integer
        UNION   -- deduplicates (node, depth) rows; see header
        SELECT e.prev_type::text, e.prev_id::bigint, e.prev_rel::text, (w.depth + e.cost)::integer
          FROM walk AS w
          CROSS JOIN LATERAL rebac_cte._reverse_edges(w.node_type, w.node_id, w.node_rel, p_at) AS e
         WHERE w.depth + e.cost <= p_max_depth
    )
    SELECT walk.node_type, walk.node_id, walk.node_rel, min(walk.depth)::integer
      FROM walk
     GROUP BY walk.node_type, walk.node_id, walk.node_rel
$$;
