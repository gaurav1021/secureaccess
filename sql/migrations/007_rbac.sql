-- 007_rbac.sql
-- Purpose: Strategy C, the RBAC0 baseline (CLAUDE.md 4.6).
--
--   rbac.roles             one role per group (role_kind 'group'), plus one
--                          singleton role per user that holds a direct grant
--                          (role_kind 'user'): RBAC0 has no direct user-permission
--                          assignment, so a direct grant needs a role of its own.
--   rbac.permissions       (action, object_type, object_id): an action is a
--                          relation of a folder or document (owner, editor,
--                          viewer, parent).
--   rbac.user_roles        user-to-role assignment. Nested groups are FLATTENED:
--                          a user is assigned to every group role whose
--                          group#member includes them, directly or transitively.
--   rbac.role_permissions  role-to-permission assignment. Folder inheritance and
--                          editor/owner implications are EXPANDED here.
--
-- Group membership checks (group#member) are answered from user_roles; groups
-- are roles, not permissions.
--
-- Indexes:
--   permissions_object_uq (object_type, object_id, action)  check / expand: find the permission
--   role_permissions_pk   (role_id, permission_id)          lookup: role -> permissions
--   role_permissions_permission_ix (permission_id, role_id) check / expand: permission -> roles
--   user_roles_pk         (user_id, role_id)                check: (user, role) probe; lookup: user -> roles
--   user_roles_role_ix    (role_id, user_id)                expand: role -> users (index-only)
--   roles_source_uq       (role_kind, source_id)            group-membership check, role resolution
--
-- Design notes:
--   * The catalogue tables (roles, permissions) have foreign keys to the
--     entity registry and the namespace.
--   * The two assignment tables have none: like the closure table (006), they
--     are derived data, written only by the rbac maintenance functions and
--     rbac.rebuild(). This keeps write costs comparable with Strategy B.
--   * Current state only; historical checks are served by Strategy A.
--
-- Idempotent: safe to execute more than once.

CREATE TABLE IF NOT EXISTS rbac.roles (
    role_id   BIGINT GENERATED ALWAYS AS IDENTITY CONSTRAINT roles_pk PRIMARY KEY,
    role_kind TEXT   NOT NULL CONSTRAINT roles_kind_ck CHECK (role_kind IN ('group', 'user')),
    source_id BIGINT NOT NULL,                       -- the group (or user) this role stands for
    CONSTRAINT roles_source_uq UNIQUE (role_kind, source_id),
    CONSTRAINT roles_source_fk FOREIGN KEY (role_kind, source_id)
        REFERENCES public.entities (entity_type, entity_id) ON DELETE RESTRICT
);

CREATE TABLE IF NOT EXISTS rbac.permissions (
    permission_id BIGINT GENERATED ALWAYS AS IDENTITY CONSTRAINT permissions_pk PRIMARY KEY,
    action        TEXT   NOT NULL,
    object_type   TEXT   NOT NULL CONSTRAINT permissions_type_ck CHECK (object_type IN ('folder', 'document')),
    object_id     BIGINT NOT NULL,
    CONSTRAINT permissions_object_uq UNIQUE (object_type, object_id, action),
    CONSTRAINT permissions_object_fk FOREIGN KEY (object_type, object_id)
        REFERENCES public.entities (entity_type, entity_id) ON DELETE RESTRICT,
    CONSTRAINT permissions_action_fk FOREIGN KEY (object_type, action)
        REFERENCES public.namespace_relations (object_type, relation)
);

CREATE TABLE IF NOT EXISTS rbac.user_roles (
    user_id BIGINT NOT NULL,
    role_id BIGINT NOT NULL,
    CONSTRAINT user_roles_pk PRIMARY KEY (user_id, role_id)
);
CREATE INDEX IF NOT EXISTS user_roles_role_ix ON rbac.user_roles (role_id, user_id);

CREATE TABLE IF NOT EXISTS rbac.role_permissions (
    role_id       BIGINT NOT NULL,
    permission_id BIGINT NOT NULL,
    CONSTRAINT role_permissions_pk PRIMARY KEY (role_id, permission_id)
);
CREATE INDEX IF NOT EXISTS role_permissions_permission_ix ON rbac.role_permissions (permission_id, role_id);
