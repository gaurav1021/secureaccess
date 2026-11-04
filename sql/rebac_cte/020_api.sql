-- rebac_cte/020_api.sql  (repeatable script)
--
-- Strategy A public API (CLAUDE.md 4.3, 4.4):
--   rebac_cte.check(user_id, permission, object_type, object_id)          -> boolean
--   rebac_cte.check_at(user_id, permission, object_type, object_id, at)   -> boolean   (historical)
--   rebac_cte.lookup(user_id, permission, object_type)                    -> SETOF bigint
--   rebac_cte.expand(permission, object_type, object_id)                  -> SETOF bigint
--   rebac_cte.lookup_at / rebac_cte.expand_at                             (historical variants)
--   rebac_cte.min_depth(...)                                              (diagnostic)
--
-- DEPTH LIMIT - exactly what happens (limit L = rebac_cte.max_depth(), default 32):
--   * A path's depth is the number of tuple edges it follows (computed_userset
--     hops are free). The search explores every (node, depth) with depth <= L.
--   * check: returns TRUE iff the user is reachable at depth <= L. Such an
--     answer is always correct (rewrites are union-only, hence monotone).
--     Otherwise, if the search was truncated - some node first reached at
--     depth exactly L has a cost-1 edge to a node or user not yet reached -
--     the result is indeterminate and the function RAISES SQLSTATE 54000
--     (program_limit_exceeded). If nothing was truncated, it returns FALSE,
--     which is then exact. It never silently returns FALSE because of the limit.
--   * expand / lookup: return the exact answer if nothing was truncated,
--     otherwise RAISE SQLSTATE 54000 (a partial set is never returned).
--   * L < 1 is rejected (SQLSTATE 22023).
--
-- Unknown relation for the object type: RAISE SQLSTATE 22023 (invalid_parameter_value).
--
-- Known limitations:
--   * Union-only rewrites; no intersection/exclusion.
--   * expand returns a flat set of user IDs, not a userset tree.
--   * Historical evaluation uses the CURRENT namespace configuration.
--   * Truncation is detected conservatively: a truncated DENY raises even if
--     the cut-off part of the graph could not have reached the user.

DROP FUNCTION IF EXISTS rebac_cte.check(bigint, text, text, bigint);  -- allow signature changes on re-apply


-- Validated depth limit.
CREATE OR REPLACE FUNCTION rebac_cte._limit()
RETURNS integer
LANGUAGE plpgsql
STABLE
AS $$
DECLARE
    v_max integer := rebac_cte.max_depth();
BEGIN
    IF v_max IS NULL OR v_max < 1 THEN
        RAISE EXCEPTION 'rebac_cte.max_depth must be >= 1 (got %)', v_max
            USING ERRCODE = 'invalid_parameter_value';
    END IF;
    RETURN v_max;
END;
$$;


-- Reject relations the namespace does not define for the type.
CREATE OR REPLACE FUNCTION rebac_cte._require_relation(p_object_type text, p_relation text)
RETURNS void
LANGUAGE plpgsql
STABLE
AS $$
BEGIN
    IF NOT EXISTS (SELECT 1
                     FROM public.namespace_relations AS nr
                    WHERE nr.object_type = p_object_type
                      AND nr.relation = p_relation) THEN
        RAISE EXCEPTION 'relation %#% is not defined in the namespace', p_object_type, p_relation
            USING ERRCODE = 'invalid_parameter_value';
    END IF;
END;
$$;


CREATE OR REPLACE FUNCTION rebac_cte._depth_exceeded(p_what text, p_max integer)
RETURNS void
LANGUAGE plpgsql
AS $$
BEGIN
    RAISE EXCEPTION 'rebac_cte: % exceeded max depth % (result indeterminate)', p_what, p_max
        USING ERRCODE = 'program_limit_exceeded',
              HINT = 'raise the limit with SET rebac_cte.max_depth = <n>';
END;
$$;


-- check worker (current state when p_at IS NULL).
CREATE OR REPLACE FUNCTION rebac_cte._check(p_user_id bigint, p_permission text, p_object_type text,
                                            p_object_id bigint, p_at timestamptz)
RETURNS boolean
LANGUAGE plpgsql
STABLE
AS $$
DECLARE
    v_max     integer := rebac_cte._limit();
    v_outcome text;
BEGIN
    PERFORM rebac_cte._require_relation(p_object_type, p_permission);

    -- Forward search from object#permission. CASE evaluates its branches
    -- lazily, so the truncation probe only runs when the user was not found.
    WITH reach AS MATERIALIZED (
        SELECT r.node_type, r.node_id, r.node_rel, r.depth
          FROM rebac_cte._reach(p_object_type, p_object_id, p_permission, p_at, v_max) AS r
    )
    SELECT CASE
             WHEN EXISTS (SELECT 1 FROM reach AS u
                           WHERE u.node_type = 'user' AND u.node_id = p_user_id AND u.node_rel IS NULL)
               THEN 'allow'
             -- truncated: a frontier node (min depth = limit) has a cost-1 edge to something unseen
             WHEN EXISTS (SELECT 1
                            FROM reach AS f
                            CROSS JOIN LATERAL rebac_cte._edges(f.node_type, f.node_id, f.node_rel, p_at) AS e
                           WHERE f.depth = v_max
                             AND f.node_rel IS NOT NULL
                             AND e.cost = 1
                             AND NOT EXISTS (SELECT 1 FROM reach AS x
                                              WHERE x.node_type = e.next_type
                                                AND x.node_id = e.next_id
                                                AND x.node_rel IS NOT DISTINCT FROM e.next_rel))
               THEN 'truncated'
             ELSE 'deny'
           END
      INTO v_outcome;

    IF v_outcome = 'truncated' THEN
        PERFORM rebac_cte._depth_exceeded('check', v_max);
    END IF;
    RETURN v_outcome = 'allow';
END;
$$;


-- expand worker: all users with the permission on the object.
CREATE OR REPLACE FUNCTION rebac_cte._expand(p_permission text, p_object_type text, p_object_id bigint,
                                             p_at timestamptz)
RETURNS SETOF bigint
LANGUAGE plpgsql
STABLE
AS $$
DECLARE
    v_max       integer := rebac_cte._limit();
    v_users     bigint[];
    v_truncated boolean;
BEGIN
    PERFORM rebac_cte._require_relation(p_object_type, p_permission);

    -- Forward search; collect user leaves and probe the frontier for truncation.
    WITH reach AS MATERIALIZED (
        SELECT r.node_type, r.node_id, r.node_rel, r.depth
          FROM rebac_cte._reach(p_object_type, p_object_id, p_permission, p_at, v_max) AS r
    )
    SELECT ARRAY(SELECT u.node_id FROM reach AS u WHERE u.node_type = 'user' AND u.node_rel IS NULL),
           EXISTS (SELECT 1
                     FROM reach AS f
                     CROSS JOIN LATERAL rebac_cte._edges(f.node_type, f.node_id, f.node_rel, p_at) AS e
                    WHERE f.depth = v_max
                      AND f.node_rel IS NOT NULL
                      AND e.cost = 1
                      AND NOT EXISTS (SELECT 1 FROM reach AS x
                                       WHERE x.node_type = e.next_type
                                         AND x.node_id = e.next_id
                                         AND x.node_rel IS NOT DISTINCT FROM e.next_rel))
      INTO v_users, v_truncated;

    IF v_truncated THEN
        PERFORM rebac_cte._depth_exceeded('expand', v_max);
    END IF;
    RETURN QUERY SELECT unnest(v_users);
END;
$$;


-- lookup worker: all objects of p_object_type on which the user has the permission.
CREATE OR REPLACE FUNCTION rebac_cte._lookup(p_user_id bigint, p_permission text, p_object_type text,
                                             p_at timestamptz)
RETURNS SETOF bigint
LANGUAGE plpgsql
STABLE
AS $$
DECLARE
    v_max       integer := rebac_cte._limit();
    v_objects   bigint[];
    v_truncated boolean;
BEGIN
    PERFORM rebac_cte._require_relation(p_object_type, p_permission);

    -- Reverse search from the user; pick nodes of the requested (type, permission).
    WITH reach AS MATERIALIZED (
        SELECT r.node_type, r.node_id, r.node_rel, r.depth
          FROM rebac_cte._reach_reverse(p_user_id, p_at, v_max) AS r
    )
    SELECT ARRAY(SELECT o.node_id FROM reach AS o
                  WHERE o.node_type = p_object_type AND o.node_rel = p_permission),
           EXISTS (SELECT 1
                     FROM reach AS f
                     CROSS JOIN LATERAL rebac_cte._reverse_edges(f.node_type, f.node_id, f.node_rel, p_at) AS e
                    WHERE f.depth = v_max
                      AND e.cost = 1
                      AND NOT EXISTS (SELECT 1 FROM reach AS x
                                       WHERE x.node_type = e.prev_type
                                         AND x.node_id = e.prev_id
                                         AND x.node_rel IS NOT DISTINCT FROM e.prev_rel))
      INTO v_objects, v_truncated;

    IF v_truncated THEN
        PERFORM rebac_cte._depth_exceeded('lookup', v_max);
    END IF;
    RETURN QUERY SELECT unnest(v_objects);
END;
$$;


-- ---- public read API ------------------------------------------------------------

CREATE OR REPLACE FUNCTION rebac_cte.check(p_user_id bigint, p_permission text, p_object_type text,
                                           p_object_id bigint)
RETURNS boolean
LANGUAGE sql
STABLE
AS $$
    SELECT rebac_cte._check(p_user_id, p_permission, p_object_type, p_object_id, NULL::timestamptz)
$$;

-- Historical check: only tuples whose [valid_from, valid_to) contains p_at.
CREATE OR REPLACE FUNCTION rebac_cte.check_at(p_user_id bigint, p_permission text, p_object_type text,
                                              p_object_id bigint, p_at timestamptz)
RETURNS boolean
LANGUAGE plpgsql
STABLE
AS $$
BEGIN
    IF p_at IS NULL THEN
        RAISE EXCEPTION 'check_at requires a timestamp' USING ERRCODE = 'invalid_parameter_value';
    END IF;
    RETURN rebac_cte._check(p_user_id, p_permission, p_object_type, p_object_id, p_at);
END;
$$;

CREATE OR REPLACE FUNCTION rebac_cte.lookup(p_user_id bigint, p_permission text, p_object_type text)
RETURNS SETOF bigint
LANGUAGE sql
STABLE
AS $$
    SELECT rebac_cte._lookup(p_user_id, p_permission, p_object_type, NULL::timestamptz)
$$;

CREATE OR REPLACE FUNCTION rebac_cte.lookup_at(p_user_id bigint, p_permission text, p_object_type text,
                                               p_at timestamptz)
RETURNS SETOF bigint
LANGUAGE sql
STABLE
AS $$
    SELECT rebac_cte._lookup(p_user_id, p_permission, p_object_type, p_at)
$$;

CREATE OR REPLACE FUNCTION rebac_cte.expand(p_permission text, p_object_type text, p_object_id bigint)
RETURNS SETOF bigint
LANGUAGE sql
STABLE
AS $$
    SELECT rebac_cte._expand(p_permission, p_object_type, p_object_id, NULL::timestamptz)
$$;

CREATE OR REPLACE FUNCTION rebac_cte.expand_at(p_permission text, p_object_type text, p_object_id bigint,
                                               p_at timestamptz)
RETURNS SETOF bigint
LANGUAGE sql
STABLE
AS $$
    SELECT rebac_cte._expand(p_permission, p_object_type, p_object_id, p_at)
$$;

-- Diagnostic: minimum depth at which the user is reached (NULL if not within the limit).
CREATE OR REPLACE FUNCTION rebac_cte.min_depth(p_user_id bigint, p_permission text, p_object_type text,
                                               p_object_id bigint, p_at timestamptz DEFAULT NULL)
RETURNS integer
LANGUAGE sql
STABLE
AS $$
    SELECT r.depth
      FROM rebac_cte._reach(p_object_type, p_object_id, p_permission, p_at, rebac_cte._limit()) AS r
     WHERE r.node_type = 'user' AND r.node_id = p_user_id AND r.node_rel IS NULL
$$;
