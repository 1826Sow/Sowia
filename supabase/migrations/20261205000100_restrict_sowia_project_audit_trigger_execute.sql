-- Restrict direct execution of the project audit trigger helper.
-- PostgreSQL checks this privilege when CREATE TRIGGER is executed; the
-- existing triggers continue to invoke the helper after this revocation.
-- The function remains owned by postgres and service_role's existing grant
-- is preserved. No trigger definitions, policies, or table privileges change.

REVOKE ALL ON FUNCTION public.sowia_project_audit_insert()
    FROM PUBLIC, anon, authenticated;
