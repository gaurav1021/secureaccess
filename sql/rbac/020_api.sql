-- rbac/020_api.sql  (repeatable script)
--
-- Strategy C read API (CLAUDE.md 4.3) over the RBAC0 tables (007_rbac.sql):
--   rbac.check(user_id, permission, object_type, object_id) -> boolean
--   rbac.lookup(user_id, permission, object_type)          -> SETOF bigint
--   rbac.expand(permission, object_type, object_id)        -> SETOF bigint
--
-- Objects (folder, document): the classic RBAC0 query
--   permission -> role_permissions -> user_roles.
-- Groups (group#member): membership is the group role's user_roles
-- (flattened), so it is answered from user_roles alone.
--
-- Unknown relation for the object type: RAISE SQLSTATE 22023, as in
-- Strategies A and B.
--
-- Known limitations:
--   * Current state only: there is no check_at. Historical checks use Strategy A.
--   * Answers are only as fresh as the RBAC tables: writes that bypass the rbac
--     mutation functions are not reflected until rbac.rebuild() runs.

CREATE OR REPLACE FUNCTION rbac._require_relation(p_object_type text, p_relation text)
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


CREATE OR REPLACE FUNCTION rbac.check(p_user_id bigint, p_permission text, p_object_type text, p_object_id bigint)
RETURNS boolean
LANGUAGE plpgsql
STABLE
AS $$
BEGIN
    PERFORM rbac._require_relation(p_object_type, p_permission);
    IF p_object_type = 'group' THEN
        -- Membership: (user, group role) probe on user_roles_pk.
        RETURN EXISTS (SELECT 1
                         FROM rbac.roles AS r
                         JOIN rbac.user_roles AS ur ON ur.role_id = r.role_id
                        WHERE r.role_kind = 'group'
                          AND r.source_id = p_object_id
                          AND ur.user_id = p_user_id);
    END IF;
    -- Permission by permissions_object_uq, its roles by role_permissions_permission_ix,
    -- then a (user, role) probe on user_roles_pk.
    RETURN EXISTS (SELECT 1
                     FROM rbac.permissions AS p
                     JOIN rbac.role_permissions AS rp ON rp.permission_id = p.permission_id
                     JOIN rbac.user_roles AS ur ON ur.role_id = rp.role_id
                    WHERE p.object_type = p_object_type
                      AND p.object_id = p_object_id
                      AND p.action = p_permission
                      AND ur.user_id = p_user_id);
END;
$$;


CREATE OR REPLACE FUNCTION rbac.lookup(p_user_id bigint, p_permission text, p_object_type text)
RETURNS SETOF bigint
LANGUAGE plpgsql
STABLE
AS $$
BEGIN
    PERFORM rbac._require_relation(p_object_type, p_permission);
    IF p_object_type = 'group' THEN
        -- The user's group roles (user_roles_pk prefix).
        RETURN QUERY
        SELECT r.source_id
          FROM rbac.user_roles AS ur
          JOIN rbac.roles AS r ON r.role_id = ur.role_id
         WHERE ur.user_id = p_user_id
           AND r.role_kind = 'group';
        RETURN;
    END IF;
    -- The user's roles, their permissions (role_permissions_pk prefix), filtered by type and action.
    RETURN QUERY
    SELECT DISTINCT p.object_id
      FROM rbac.user_roles AS ur
      JOIN rbac.role_permissions AS rp ON rp.role_id = ur.role_id
      JOIN rbac.permissions AS p ON p.permission_id = rp.permission_id
     WHERE ur.user_id = p_user_id
       AND p.object_type = p_object_type
       AND p.action = p_permission;
END;
$$;


CREATE OR REPLACE FUNCTION rbac.expand(p_permission text, p_object_type text, p_object_id bigint)
RETURNS SETOF bigint
LANGUAGE plpgsql
STABLE
AS $$
BEGIN
    PERFORM rbac._require_relation(p_object_type, p_permission);
    IF p_object_type = 'group' THEN
        -- Users of the group role (user_roles_role_ix, index-only).
        RETURN QUERY
        SELECT ur.user_id
          FROM rbac.roles AS r
          JOIN rbac.user_roles AS ur ON ur.role_id = r.role_id
         WHERE r.role_kind = 'group'
           AND r.source_id = p_object_id;
        RETURN;
    END IF;
    -- Roles holding the permission, then their users (user_roles_role_ix).
    RETURN QUERY
    SELECT DISTINCT ur.user_id
      FROM rbac.permissions AS p
      JOIN rbac.role_permissions AS rp ON rp.permission_id = p.permission_id
      JOIN rbac.user_roles AS ur ON ur.role_id = rp.role_id
     WHERE p.object_type = p_object_type
       AND p.object_id = p_object_id
       AND p.action = p_permission;
END;
$$;
