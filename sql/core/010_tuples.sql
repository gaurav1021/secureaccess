-- core/010_tuples.sql  (repeatable script; applied before the strategy scripts)
--
-- Shared tuple-store writes used by every ReBAC strategy's mutation functions.
-- They only write public.relationship_tuples; each strategy layers its own
-- derived-state maintenance on top (none for rebac_cte, the closure for
-- rebac_closure).
--
--   public.tuple_grant(...)   -> integer  1 if inserted, 0 if an identical active tuple exists
--   public.tuple_revoke(...)  -> integer  1 if revoked (valid_to = now()), 0 if no active copy
--   public.lock_object(type, id)          row lock on public.objects until commit
--
-- Revocation never deletes. now() is the transaction START time, so
-- tuple_revoke raises SQLSTATE 55000 instead of writing an empty or inverted
-- interval when (a) the tuple was granted in this transaction, or (b) this
-- transaction started before the granting one (retry in a new transaction).
--
-- Known limitations: valid_from/valid_to record transaction start time, not commit time.

CREATE OR REPLACE FUNCTION public.tuple_grant(p_object_type text, p_object_id bigint, p_relation text,
                                              p_subject_type text, p_subject_id bigint,
                                              p_subject_relation text DEFAULT NULL)
RETURNS integer
LANGUAGE plpgsql
AS $$
DECLARE
    v_n integer;
BEGIN
    -- Insert unless an identical ACTIVE tuple exists (partial unique index rt_active_uq).
    INSERT INTO public.relationship_tuples
        (object_type, object_id, relation, subject_type, subject_id, subject_relation)
    VALUES (p_object_type, p_object_id, p_relation, p_subject_type, p_subject_id, p_subject_relation)
    ON CONFLICT (object_type, object_id, relation, subject_type, subject_id, subject_relation)
        WHERE valid_to IS NULL
    DO NOTHING;
    GET DIAGNOSTICS v_n = ROW_COUNT;
    RETURN v_n;
END;
$$;


CREATE OR REPLACE FUNCTION public.tuple_revoke(p_object_type text, p_object_id bigint, p_relation text,
                                               p_subject_type text, p_subject_id bigint,
                                               p_subject_relation text DEFAULT NULL)
RETURNS integer
LANGUAGE plpgsql
AS $$
DECLARE
    v_tuple_id   bigint;
    v_valid_from timestamptz;
BEGIN
    -- Lock the active copy, if any. Concurrent revokers serialize here; the
    -- second re-checks valid_to IS NULL after the first commits and finds nothing.
    SELECT t.tuple_id, t.valid_from
      INTO v_tuple_id, v_valid_from
      FROM public.relationship_tuples AS t
     WHERE t.object_type = p_object_type
       AND t.object_id = p_object_id
       AND t.relation = p_relation
       AND t.subject_type = p_subject_type
       AND t.subject_id = p_subject_id
       AND t.subject_relation IS NOT DISTINCT FROM p_subject_relation
       AND t.valid_to IS NULL
       FOR UPDATE;

    IF v_tuple_id IS NULL THEN
        RETURN 0;
    END IF;

    -- valid_to = now() must be > valid_from (rt_validity_ck). Two ways it is not:
    IF v_valid_from = now() THEN
        -- (a) granted in this very transaction (same start timestamp).
        RAISE EXCEPTION 'cannot revoke tuple % in the transaction that granted it', v_tuple_id
            USING ERRCODE = 'object_not_in_prerequisite_state',
                  DETAIL = format('valid_from = now() = %s; the interval [valid_from, valid_to) would be empty',
                                  v_valid_from),
                  HINT = 'commit the grant first; validity intervals use transaction start time';
    ELSIF v_valid_from > now() THEN
        -- (b) this transaction STARTED BEFORE the granting transaction but sees its
        --     commit (READ COMMITTED takes a new snapshot per statement).
        RAISE EXCEPTION 'cannot revoke tuple %: this transaction started before the transaction that granted it',
                        v_tuple_id
            USING ERRCODE = 'object_not_in_prerequisite_state',
                  DETAIL = format('valid_from = %s is later than this transaction''s start time now() = %s',
                                  v_valid_from, now()),
                  HINT = 'retry the revocation in a new transaction';
    END IF;

    UPDATE public.relationship_tuples SET valid_to = now() WHERE tuple_id = v_tuple_id;
    RETURN 1;
END;
$$;


-- Row lock on the object until commit; used to serialize moves of one object.
CREATE OR REPLACE FUNCTION public.lock_object(p_object_type text, p_object_id bigint)
RETURNS void
LANGUAGE sql
AS $$
    SELECT NULL::void
      FROM public.objects AS o
     WHERE o.object_id = p_object_id
       AND o.object_type = p_object_type
       FOR UPDATE
$$;
