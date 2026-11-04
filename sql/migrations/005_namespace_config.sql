-- 005_namespace_config.sql
-- Purpose: initial namespace configuration (CLAUDE.md 4.2), as data.
--
--   group#member     : this                     (nested groups via group:<id>#member subjects)
--   <T>#owner        : this
--   <T>#editor       : this | computed(owner)
--   <T>#viewer       : this | computed(editor) | tuple_to_userset(parent -> viewer)
--   <T>#parent       : this                     (T in folder, document)
--
-- Convention: document:D#parent@folder:F means "F is the parent of D".
-- Only `viewer` inherits through `parent` (editor/owner do not), exactly as
-- specified in CLAUDE.md 4.2.
--
-- Idempotent: ON CONFLICT DO NOTHING on every insert.

INSERT INTO public.namespace_relations (object_type, relation) VALUES
    ('group'::TEXT,    'member'::TEXT),
    ('folder',   'owner'), ('folder',   'editor'), ('folder',   'viewer'), ('folder',   'parent'),
    ('document', 'owner'), ('document', 'editor'), ('document', 'viewer'), ('document', 'parent')
ON CONFLICT DO NOTHING;

INSERT INTO public.namespace_rewrites
    (object_type, relation, rewrite_kind, computed_relation, tupleset_relation, ttu_relation)
VALUES
    ('group'::TEXT, 'member'::TEXT, 'this'::TEXT, NULL::TEXT, NULL::TEXT, NULL::TEXT),

    ('folder',   'owner',  'this',             NULL,     NULL,     NULL),
    ('folder',   'editor', 'this',             NULL,     NULL,     NULL),
    ('folder',   'editor', 'computed_userset', 'owner',  NULL,     NULL),
    ('folder',   'viewer', 'this',             NULL,     NULL,     NULL),
    ('folder',   'viewer', 'computed_userset', 'editor', NULL,     NULL),
    ('folder',   'viewer', 'tuple_to_userset', NULL,     'parent', 'viewer'),
    ('folder',   'parent', 'this',             NULL,     NULL,     NULL),

    ('document', 'owner',  'this',             NULL,     NULL,     NULL),
    ('document', 'editor', 'this',             NULL,     NULL,     NULL),
    ('document', 'editor', 'computed_userset', 'owner',  NULL,     NULL),
    ('document', 'viewer', 'this',             NULL,     NULL,     NULL),
    ('document', 'viewer', 'computed_userset', 'editor', NULL,     NULL),
    ('document', 'viewer', 'tuple_to_userset', NULL,     'parent', 'viewer'),
    ('document', 'parent', 'this',             NULL,     NULL,     NULL)
ON CONFLICT DO NOTHING;

-- Sanity assertion: every tuple_to_userset target relation must be defined on
-- at least one non-user type (its target type is only known from tuples).
DO $$
DECLARE
    v_bad TEXT;
BEGIN
    SELECT string_agg(w.object_type || '#' || w.relation || ' -> ' || w.ttu_relation, ', ')
      INTO v_bad
      FROM public.namespace_rewrites AS w
     WHERE w.rewrite_kind = 'tuple_to_userset'
       AND NOT EXISTS (
            SELECT 1
              FROM public.namespace_relations AS r
             WHERE r.relation = w.ttu_relation
               AND r.object_type <> 'user');
    IF v_bad IS NOT NULL THEN
        RAISE EXCEPTION 'tuple_to_userset target relation undefined: %', v_bad;
    END IF;
END;
$$;
