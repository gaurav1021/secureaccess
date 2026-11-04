-- 003_namespace.sql
-- Purpose: namespace configuration tables - authorization rules stored as data
-- (CLAUDE.md 4.2). Rows are inserted by 005_namespace_config.sql.
--
-- Rewrite semantics (union-only Zanzibar userset rewrites). A relation's
-- userset is the UNION of all its rewrite rows:
--   this              direct tuples on (object, relation), including usersets
--                     such as group:<id>#member as subjects.
--   computed_userset  the userset of `computed_relation` on the SAME object.
--   tuple_to_userset  for each DIRECT tuple (object, tupleset_relation, target),
--                     the userset of `ttu_relation` on that target object.
--
-- Known limitations:
--   * Intersection and exclusion rewrites are out of scope (union only).
--   * `ttu_relation` has no FK: the target object's type is only known from the
--     tuples at run time. 005 asserts that some type defines it.
--   * The namespace is not versioned; historical checks use the current rules.
--
-- Idempotent: safe to execute more than once.

CREATE TABLE IF NOT EXISTS public.namespace_relations (
    object_type TEXT NOT NULL
        CONSTRAINT nr_type_ck CHECK (object_type IN ('user', 'group', 'folder', 'document')),
    relation    TEXT NOT NULL
        CONSTRAINT nr_relation_ck CHECK (relation ~ '^[a-z][a-z0-9_]*$'),
    CONSTRAINT namespace_relations_pk PRIMARY KEY (object_type, relation)
);

CREATE TABLE IF NOT EXISTS public.namespace_rewrites (
    rewrite_id        BIGINT GENERATED ALWAYS AS IDENTITY CONSTRAINT namespace_rewrites_pk PRIMARY KEY,
    object_type       TEXT NOT NULL,
    relation          TEXT NOT NULL,
    rewrite_kind      TEXT NOT NULL
        CONSTRAINT nw_kind_ck CHECK (rewrite_kind IN ('this', 'computed_userset', 'tuple_to_userset')),
    computed_relation TEXT NULL,  -- computed_userset: relation on the same object
    tupleset_relation TEXT NULL,  -- tuple_to_userset: relation whose direct tuples point at targets
    ttu_relation      TEXT NULL,  -- tuple_to_userset: relation evaluated on each target
    CONSTRAINT nw_rel_fk FOREIGN KEY (object_type, relation)
        REFERENCES public.namespace_relations (object_type, relation),
    -- MATCH SIMPLE (default): not checked when computed_relation / tupleset_relation is NULL.
    CONSTRAINT nw_computed_fk FOREIGN KEY (object_type, computed_relation)
        REFERENCES public.namespace_relations (object_type, relation),
    CONSTRAINT nw_tupleset_fk FOREIGN KEY (object_type, tupleset_relation)
        REFERENCES public.namespace_relations (object_type, relation),
    -- Exactly the columns required by each kind are populated; a computed
    -- userset may not point at its own relation (a trivial self-loop).
    CONSTRAINT nw_shape_ck CHECK (
        (rewrite_kind = 'this'
            AND computed_relation IS NULL AND tupleset_relation IS NULL AND ttu_relation IS NULL)
     OR (rewrite_kind = 'computed_userset'
            AND computed_relation IS NOT NULL AND tupleset_relation IS NULL AND ttu_relation IS NULL
            AND computed_relation <> relation)
     OR (rewrite_kind = 'tuple_to_userset'
            AND computed_relation IS NULL AND tupleset_relation IS NOT NULL AND ttu_relation IS NOT NULL)
    ),
    CONSTRAINT nw_uq UNIQUE NULLS NOT DISTINCT
        (object_type, relation, rewrite_kind, computed_relation, tupleset_relation, ttu_relation)
);
