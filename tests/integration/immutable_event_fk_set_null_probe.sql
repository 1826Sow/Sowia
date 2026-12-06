-- Reproduce the interaction between ON DELETE SET NULL and append-only
-- event triggers. Synthetic disposable PostgreSQL only.

\set ON_ERROR_STOP on

CREATE TABLE public.harness_auth_users (
  id uuid PRIMARY KEY
);
CREATE TABLE public.harness_immutable_events (
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  actor_user_id uuid REFERENCES public.harness_auth_users(id) ON DELETE SET NULL,
  event_type text NOT NULL
);

CREATE FUNCTION public.harness_reject_event_mutation()
RETURNS trigger
LANGUAGE plpgsql
SET search_path = ''
AS $function$
BEGIN
  RAISE EXCEPTION 'append-only event records cannot be changed'
    USING ERRCODE = '42501';
END;
$function$;

CREATE TRIGGER harness_immutable_event_guard
BEFORE UPDATE OR DELETE ON public.harness_immutable_events
FOR EACH ROW EXECUTE FUNCTION public.harness_reject_event_mutation();

INSERT INTO public.harness_auth_users(id)
VALUES ('aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa');
INSERT INTO public.harness_immutable_events(actor_user_id,event_type)
VALUES ('aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa','synthetic_audit_event');

DO $check_fk_action$
DECLARE
  v_blocked boolean := false;
  v_state text;
BEGIN
  BEGIN
    DELETE FROM public.harness_auth_users
    WHERE id='aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa';
  EXCEPTION WHEN OTHERS THEN
    GET STACKED DIAGNOSTICS v_state = RETURNED_SQLSTATE;
    IF v_state = '42501' THEN
      v_blocked := true;
    ELSE
      RAISE;
    END IF;
  END;

  IF NOT v_blocked THEN
    RAISE EXCEPTION 'expected append-only trigger to block FK SET NULL action';
  END IF;

  IF NOT EXISTS (
    SELECT 1 FROM public.harness_auth_users
    WHERE id='aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa'
  ) THEN
    RAISE EXCEPTION 'parent row was unexpectedly deleted';
  END IF;

  IF NOT EXISTS (
    SELECT 1 FROM public.harness_immutable_events
    WHERE actor_user_id='aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa'
      AND event_type='synthetic_audit_event'
  ) THEN
    RAISE EXCEPTION 'audit event was unexpectedly modified';
  END IF;
END
$check_fk_action$;

SELECT 'PASS: append-only trigger blocks FK ON DELETE SET NULL; both rows remain intact' AS result;
