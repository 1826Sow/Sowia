-- Execute the actual candidate migration against a synthetic trigger-only helper.
-- Ephemeral PostgreSQL CI only; never connects to Supabase or production.

\set ON_ERROR_STOP on

CREATE TABLE public.harness_audit_log (
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  note text NOT NULL
);
CREATE TABLE public.harness_trigger_source (
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  note text NOT NULL
);

CREATE FUNCTION public.sowia_project_audit_insert()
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

-- Reproduce the broad historical ACL and an already-created trigger.
GRANT EXECUTE ON FUNCTION public.sowia_project_audit_insert() TO PUBLIC;
GRANT EXECUTE ON FUNCTION public.sowia_project_audit_insert() TO service_role;
CREATE TRIGGER harness_audit_after_insert
AFTER INSERT ON public.harness_trigger_source
FOR EACH ROW EXECUTE FUNCTION public.sowia_project_audit_insert();

-- Run the exact additive migration candidate from this branch.
\ir ../../supabase/migrations/20261205000100_restrict_sowia_project_audit_trigger_execute.sql

DO $check_acl$
BEGIN
  IF has_function_privilege('anon','public.sowia_project_audit_insert()','EXECUTE') THEN
    RAISE EXCEPTION 'anon unexpectedly retains EXECUTE';
  END IF;
  IF has_function_privilege('authenticated','public.sowia_project_audit_insert()','EXECUTE') THEN
    RAISE EXCEPTION 'authenticated unexpectedly retains EXECUTE';
  END IF;
  IF has_function_privilege('service_role','public.sowia_project_audit_insert()','EXECUTE') IS NOT TRUE THEN
    RAISE EXCEPTION 'service_role grant was not preserved';
  END IF;
END
$check_acl$;

INSERT INTO public.harness_trigger_source(note) VALUES ('trigger-still-runs');

DO $check_trigger$
BEGIN
  IF (SELECT count(*) FROM public.harness_audit_log WHERE note='trigger-still-runs') <> 1 THEN
    RAISE EXCEPTION 'trigger did not execute after ACL migration';
  END IF;
END
$check_trigger$;

SELECT 'PASS: candidate migration removes direct EXECUTE and preserves existing trigger execution' AS result;
