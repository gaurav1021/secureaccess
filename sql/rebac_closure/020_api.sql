-- rebac_closure/020_api.sql  (repeatable script)
--
-- Strategy B read API (CLAUDE.md 4.3): indexed lookups on rebac_closure.closure.
--   rebac_closure.check(user_id, permission, object_type, object_id) -> boolean   (closure_pk)
--   rebac_closure.lookup(user_id, permission, object_type)          -> SETOF bigint (closure_pk prefix)
--   rebac_closure.expand(permission, object_type, object_id)        -> SETOF bigint (closure_object_ix)
--
-- Unknown relation for the object type: RAISE SQLSTATE 22023, as in Strategy A.
--
-- Known limitations:
--   * Current state only: there is no check_at. Historical checks use Strategy A.
--   * Answers are only as fresh as the closure: writes that bypass the
--     rebac_closure mutation functions (raw INSERT/UPDATE on
--     public.relationship_tuples, or Strategy A's mutations) are NOT reflected
--     until rebac_closure.rebuild() runs.

CREATE OR REPLACE FUNCTION rebac_closure._require_relation(p_object_type text, p_relation text)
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


CREATE OR REPLACE FUNCTION rebac_closure.check(p_user_id bigint, p_permission text, p_object_type text,
                                               p_object_id bigint)
RETURNS boolean
LANGUAGE plpgsql
STABLE
AS $$
BEGIN
    PERFORM rebac_closure._require_relation(p_object_type, p_permission);
    -- Exact primary-key probe.
    RETURN EXISTS (SELECT 1
                     FROM rebac_closure.closure AS c
                    WHERE c.user_id = p_user_id
                      AND c.permission = p_permission
                      AND c.object_type = p_object_type
                      AND c.object_id = p_object_id);
END;
$$;


CREATE OR REPLACE FUNCTION rebac_closure.lookup(p_user_id bigint, p_permission text, p_object_type text)
RETURNS SETOF bigint
LANGUAGE plpgsql
STABLE
AS $$
BEGIN
    PERFORM rebac_closure._require_relation(p_object_type, p_permission);
    -- Range scan on the primary-key prefix (user_id, permission, object_type).
    RETURN QUERY
        SELECT c.object_id
          FROM rebac_closure.closure AS c
         WHERE c.user_id = p_user_id
           AND c.permission = p_permission
           AND c.object_type = p_object_type;
END;
$$;


CREATE OR REPLACE FUNCTION rebac_closure.expand(p_permission text, p_object_type text, p_object_id bigint)
RETURNS SETOF bigint
LANGUAGE plpgsql
STABLE
AS $$
BEGIN
    PERFORM rebac_closure._require_relation(p_object_type, p_permission);
    -- Index-only range scan on closure_object_ix prefix (object_type, object_id, permission).
    RETURN QUERY
        SELECT c.user_id
          FROM rebac_closure.closure AS c
         WHERE c.object_type = p_object_type
           AND c.object_id = p_object_id
           AND c.permission = p_permission;
END;
$$;
