-- 004_relationship_tuples.sql
-- Purpose: the relationship tuple store (CLAUDE.md 4.1).
--
-- A tuple reads   object_type:object_id#relation@subject_type:subject_id[#subject_relation]
-- e.g.            document:7#parent@folder:3          (folder 3 is the parent of document 7)
--                 folder:3#viewer@group:2#member      (members of group 2 view folder 3)
--
-- Temporal model: a tuple is active over the half-open interval
-- [valid_from, valid_to); valid_to IS NULL means currently active.
-- Revocation never deletes - it sets valid_to - so history is preserved.
--
-- Known limitations (see PROGRESS.md):
--   * now() is the transaction START time, so valid_from/valid_to record
--     transaction time, not commit time.
--   * No per-relation subject-type restrictions: any subject that satisfies the
--     FKs is accepted (e.g. a user as a document's `parent`). Evaluators must
--     treat such tuples by the plain rewrite semantics.
--   * "Never delete" is a convention of the mutation API, not enforced by a trigger.
--
-- Idempotent: safe to execute more than once.

CREATE TABLE IF NOT EXISTS public.relationship_tuples (
    tuple_id         BIGINT      GENERATED ALWAYS AS IDENTITY CONSTRAINT relationship_tuples_pk PRIMARY KEY,
    object_type      TEXT        NOT NULL,
    object_id        BIGINT      NOT NULL,
    relation         TEXT        NOT NULL,
    subject_type     TEXT        NOT NULL,
    subject_id       BIGINT      NOT NULL,
    subject_relation TEXT        NULL,      -- NULL: the subject entity itself
    valid_from       TIMESTAMPTZ NOT NULL DEFAULT now(),
    valid_to         TIMESTAMPTZ NULL,      -- NULL: currently active
    CONSTRAINT rt_object_fk FOREIGN KEY (object_type, object_id)
        REFERENCES public.entities (entity_type, entity_id) ON DELETE RESTRICT,
    CONSTRAINT rt_subject_fk FOREIGN KEY (subject_type, subject_id)
        REFERENCES public.entities (entity_type, entity_id) ON DELETE RESTRICT,
    CONSTRAINT rt_relation_fk FOREIGN KEY (object_type, relation)
        REFERENCES public.namespace_relations (object_type, relation),
    -- MATCH SIMPLE: when subject_relation IS NULL the FK is not checked.
    CONSTRAINT rt_subject_relation_fk FOREIGN KEY (subject_type, subject_relation)
        REFERENCES public.namespace_relations (object_type, relation) MATCH SIMPLE,
    CONSTRAINT rt_validity_ck CHECK (valid_to IS NULL OR valid_to > valid_from)
);

-- At most one ACTIVE copy of any tuple. NULLS NOT DISTINCT makes two active
-- tuples that both have subject_relation NULL count as duplicates.
-- Its leading columns (object_type, object_id, relation) also serve forward
-- traversal of active tuples.
CREATE UNIQUE INDEX IF NOT EXISTS rt_active_uq ON public.relationship_tuples
    (object_type, object_id, relation, subject_type, subject_id, subject_relation)
    NULLS NOT DISTINCT
    WHERE valid_to IS NULL;

-- Reverse traversal of active tuples (who/what does this subject reach?), used by lookup.
CREATE INDEX IF NOT EXISTS rt_active_reverse_ix ON public.relationship_tuples
    (subject_type, subject_id, subject_relation, relation)
    WHERE valid_to IS NULL;

-- Historical (check_at) traversal over all versions of a tuple.
CREATE INDEX IF NOT EXISTS rt_history_ix ON public.relationship_tuples
    (object_type, object_id, relation, valid_from, valid_to);
