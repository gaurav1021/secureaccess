-- rebac_closure/010_graph.sql  (repeatable script)
--
-- Strategy B - materialized closure (CLAUDE.md 4.5). This file: the
-- namespace-driven graph primitives over the CURRENT tuple state, the full
-- recomputation (compute_full / rebuild) and a consistency diff.
--
-- Graph model and edge semantics are identical to Strategy A and the oracle
-- (see sql/rebac_cte/010_traversal.sql), restricted to the current state
-- (valid_to IS NULL). Strategy B keeps its own copies of the edge functions so
-- it does not depend on the rebac_cte schema.
--
-- Unlike Strategy A, closure computation has NO depth limit: recursion over
-- nodes uses UNION on the node (or (user, node)) alone, so every node is
-- visited once per search and cycles terminate. The closure therefore holds the
-- exact (unbounded) semantics, i.e. the oracle's.
--
-- Known limitations:
--   * Current state only. Historical checks are served by Strategy A.
--   * Union-only rewrites (no intersection/exclusion).

-- Outgoing edges of a userset node (current state). next_rel IS NULL marks a user leaf.
CREATE OR REPLACE FUNCTION rebac_closure._edges(p_type text, p_id bigint, p_rel text)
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


-- Incoming edges of a node, or of a user leaf when p_rel IS NULL (exact inverse of _edges).
CREATE OR REPLACE FUNCTION rebac_closure._reverse_edges(p_type text, p_id bigint, p_rel text)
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


-- The graph edges contributed by ONE tuple, according to the namespace rules
-- (independent of whether the tuple is currently active):
--   * as a `this` tuple of its own userset (object#relation -> subject), and
--   * as a tupleset tuple of every tuple_to_userset rule that reads its relation.
-- to_rel IS NULL marks a user leaf.
CREATE OR REPLACE FUNCTION rebac_closure._tuple_edges(p_object_type text, p_object_id bigint, p_relation text,
                                                      p_subject_type text, p_subject_id bigint,
                                                      p_subject_relation text)
RETURNS TABLE (from_type text, from_id bigint, from_rel text, to_type text, to_id bigint, to_rel text)
LANGUAGE sql
STABLE
AS $$
    SELECT p_object_type, p_object_id, p_relation, p_subject_type, p_subject_id, p_subject_relation
      FROM public.namespace_rewrites AS w
     WHERE w.object_type = p_object_type
       AND w.relation = p_relation
       AND w.rewrite_kind = 'this'
       AND (p_subject_relation IS NOT NULL OR p_subject_type = 'user')
    UNION ALL
    SELECT p_object_type, p_object_id, w.relation, p_subject_type, p_subject_id, w.ttu_relation
      FROM public.namespace_rewrites AS w
      JOIN public.namespace_relations AS nr
        ON nr.object_type = p_subject_type AND nr.relation = w.ttu_relation
     WHERE w.object_type = p_object_type
       AND w.tupleset_relation = p_relation
       AND w.rewrite_kind = 'tuple_to_userset'
       AND p_subject_relation IS NULL
$$;


-- Every node whose userset includes (p_type, p_id, p_rel)'s, including itself
-- (reverse reachability, current state, unbounded; UNION on nodes stops cycles).
CREATE OR REPLACE FUNCTION rebac_closure._ancestors(p_type text, p_id bigint, p_rel text)
RETURNS TABLE (node_type text, node_id bigint, node_rel text)
LANGUAGE sql
STABLE
AS $$
    WITH RECURSIVE anc (node_type, node_id, node_rel) AS (
        SELECT p_type::text, p_id::bigint, p_rel::text
        UNION
        SELECT e.prev_type::text, e.prev_id::bigint, e.prev_rel::text
          FROM anc AS a
          CROSS JOIN LATERAL rebac_closure._reverse_edges(a.node_type, a.node_id, a.node_rel) AS e
    )
    SELECT anc.node_type, anc.node_id, anc.node_rel FROM anc
$$;


-- Users of a userset according to the closure table; for a user leaf
-- (p_rel IS NULL, p_type = 'user') the user itself.
CREATE OR REPLACE FUNCTION rebac_closure._users_of(p_type text, p_id bigint, p_rel text)
RETURNS TABLE (user_id bigint)
LANGUAGE sql
STABLE
AS $$
    SELECT p_id WHERE p_rel IS NULL AND p_type = 'user'
    UNION ALL
    SELECT c.user_id
      FROM rebac_closure.closure AS c
     WHERE p_rel IS NOT NULL
       AND c.object_type = p_type
       AND c.object_id = p_id
       AND c.permission = p_rel
$$;


-- Full recomputation from the current tuples: for every user, a reverse search
-- from the user leaf collects every userset containing the user. UNION on
-- (user, node) bounds the work and terminates on cycles.
CREATE OR REPLACE FUNCTION rebac_closure.compute_full()
RETURNS TABLE (user_id bigint, permission text, object_type text, object_id bigint)
LANGUAGE sql
STABLE
AS $$
    WITH RECURSIVE reach (user_id, node_type, node_id, node_rel) AS (
        SELECT u.user_id, 'user'::text, u.user_id, NULL::text
          FROM public.users AS u
        UNION
        SELECT r.user_id, e.prev_type::text, e.prev_id::bigint, e.prev_rel::text
          FROM reach AS r
          CROSS JOIN LATERAL rebac_closure._reverse_edges(r.node_type, r.node_id, r.node_rel) AS e
    )
    SELECT reach.user_id, reach.node_rel, reach.node_type, reach.node_id
      FROM reach
     WHERE reach.node_rel IS NOT NULL     -- drop the starting user leaves
$$;


-- Differences between the stored closure and a full recomputation
-- ('missing' = should be present, 'extra' = should not). Empty when consistent.
CREATE OR REPLACE FUNCTION rebac_closure.diff()
RETURNS TABLE (kind text, user_id bigint, permission text, object_type text, object_id bigint)
LANGUAGE sql
STABLE
AS $$
    WITH truth AS MATERIALIZED (
        SELECT f.user_id, f.permission, f.object_type, f.object_id FROM rebac_closure.compute_full() AS f
    )
    SELECT 'missing'::text, t.user_id, t.permission, t.object_type, t.object_id
      FROM truth AS t
     WHERE NOT EXISTS (SELECT 1 FROM rebac_closure.closure AS c
                        WHERE c.user_id = t.user_id AND c.permission = t.permission
                          AND c.object_type = t.object_type AND c.object_id = t.object_id)
    UNION ALL
    SELECT 'extra'::text, c.user_id, c.permission, c.object_type, c.object_id
      FROM rebac_closure.closure AS c
     WHERE NOT EXISTS (SELECT 1 FROM truth AS t
                        WHERE t.user_id = c.user_id AND t.permission = c.permission
                          AND t.object_type = c.object_type AND t.object_id = c.object_id)
$$;
