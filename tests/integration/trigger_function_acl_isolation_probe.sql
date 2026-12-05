-- Synthetic PostgreSQL proof: revoking PUBLIC EXECUTE from a trigger function
-- does not prevent an already-created trigger from invoking it.
-- Ephemeral CI database only; no Supabase or production connection.

\set ON_ERROR_STOP on

CREATE TABLE public.harness_audit_log (
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  note text NOT NULL
);
CREATE TABLE public.harness_trigger_source (
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  note text NOT NULL
);

CREATE FUNCTION public.harness_audit_trigger()
RETURNS trigger
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = ''
AS $function$
BEGIN
  INSERT INTO public.harness_audit_log(note) VALUES (NEW.note);
  RETURN NEW;
END;
$function$;

-- Reproduce the broad default ACL first, then attach the trigger.
GRANT EXECUTE ON FUNCTION public.harness_audit_trigger() TO PUBLIC;
CREATE TRIGGER harness_audit_after_insert
AFTER INSERT ON public.harness_trigger_source
FOR EACH ROW EXECUTE FUNCTION public.harness_audit_trigger();

-- Remove direct API execution grants. Trigger execution should remain operational.
REVOKE ALL ON FUNCTION public.harness_audit_trigger() FROM PUBLIC;
REVOKE ALL ON FUNCTION public.harness_audit_trigger() FROM anon, authenticated;
GRANT EXECUTE ON FUNCTION public.harness_audit_trigger() TO service_role;

DO $check_acl$
BEGIN
  IF has_function_privilege('anon','public.harness_audit_trigger()','EXECUTE') THEN
    RAISE EXCEPTION 'anon unexpectedly retains EXECUTE';
  END IF;
  IF has_function_privilege('authenticated','public.harness_audit_trigger()','EXECUTE') THEN
    RAISE EXCEPTION 'authenticated unexpectedly retains EXECUTE';
  END IF;
  IF NOT has_function_privilege('service_role','public.harness_audit_trigger()','EXECUTE') THEN
    RAISE EXCEPTION 'service_role lost EXECUTE';
  END IF;
END
$check_acl$;

INSERT INTO public.harness_trigger_source(note) VALUES ('trigger-still-runs');

DO $check_trigger$
BEGIN
  IF (SELECT count(*) FROM public.harness_audit_log WHERE note='trigger-still-runs') <> 1 THEN
    RAISE EXCEPTION 'trigger did not execute after PUBLIC EXECUTE revocation';
  END IF;
END
$check_trigger$;

SELECT 'PASS: trigger executes after PUBLIC/anon/authenticated EXECUTE revocation' AS result;
