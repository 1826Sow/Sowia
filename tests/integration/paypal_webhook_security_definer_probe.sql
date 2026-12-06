-- Isolated SECURITY DEFINER hardening regression probe.
-- Runs only in the ephemeral PostgreSQL service from GitHub Actions.
-- Does not modify the source migration, Supabase, or any hosted project.

\set ON_ERROR_STOP on

CREATE OR REPLACE FUNCTION public.claim_sowia_paypal_webhook_event_hardened(
    p_event_id text,
    p_event_type text,
    p_resource_id text
)
RETURNS boolean
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = ''
AS $$
DECLARE
    claimed_event_id text;
BEGIN
    IF p_event_id IS NULL
       OR pg_catalog.length(p_event_id) < 1
       OR pg_catalog.length(p_event_id) > 200 THEN
        RAISE EXCEPTION 'Invalid PayPal event ID';
    END IF;

    INSERT INTO public.sowia_paypal_webhook_events (
        event_id, event_type, resource_id, processing_status
    )
    VALUES (p_event_id, p_event_type, p_resource_id, 'processing')
    ON CONFLICT (event_id) DO UPDATE
       SET processing_status = 'processing',
           event_type = excluded.event_type,
           resource_id = excluded.resource_id,
           received_at = pg_catalog.now(),
           processed_at = null
     WHERE public.sowia_paypal_webhook_events.processing_status IN ('received', 'failed')
    RETURNING event_id INTO claimed_event_id;

    RETURN claimed_event_id IS NOT NULL;
END;
$$;

REVOKE ALL ON FUNCTION public.claim_sowia_paypal_webhook_event_hardened(text, text, text)
    FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION public.claim_sowia_paypal_webhook_event_hardened(text, text, text)
    TO service_role;

DO $$
DECLARE
    fn_oid oid := 'public.claim_sowia_paypal_webhook_event_hardened(text,text,text)'::regprocedure;
    fn_config text[];
    fn_owner name;
    fn_acl aclitem[];
BEGIN
    SELECT proconfig, pg_catalog.pg_get_userbyid(proowner), proacl
      INTO fn_config, fn_owner, fn_acl
      FROM pg_catalog.pg_proc
     WHERE oid = fn_oid;

    IF NOT EXISTS (
        SELECT 1 FROM pg_catalog.unnest(fn_config) AS cfg
        WHERE cfg = 'search_path=""'
    ) THEN
        RAISE EXCEPTION 'SECURITY DEFINER function is not pinned to an empty search_path: %', fn_config;
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_catalog.pg_proc
        WHERE oid = fn_oid AND prosecdef
    ) THEN
        RAISE EXCEPTION 'Function is not SECURITY DEFINER';
    END IF;

    IF EXISTS (
        SELECT 1
          FROM pg_catalog.aclexplode(
              COALESCE(fn_acl, pg_catalog.acldefault('f', (SELECT proowner FROM pg_catalog.pg_proc WHERE oid=fn_oid)))
          ) AS a
         WHERE a.grantee = 0 AND a.privilege_type = 'EXECUTE'
    ) THEN
        RAISE EXCEPTION 'PUBLIC unexpectedly has EXECUTE';
    END IF;

    IF has_function_privilege('anon', fn_oid, 'EXECUTE')
       OR has_function_privilege('authenticated', fn_oid, 'EXECUTE') THEN
        RAISE EXCEPTION 'Client role unexpectedly has EXECUTE';
    END IF;

    IF NOT has_function_privilege('service_role', fn_oid, 'EXECUTE') THEN
        RAISE EXCEPTION 'service_role lacks EXECUTE';
    END IF;

    RAISE NOTICE 'Hardened function owner: %; config: %', fn_owner, fn_config;
END $$;

DO $$
DECLARE
    claimed boolean;
BEGIN
    claimed := public.claim_sowia_paypal_webhook_event_hardened(
        'synthetic-hardened-event-0001',
        'PAYMENT.CAPTURE.COMPLETED',
        'synthetic-hardened-resource-0001'
    );
    IF claimed IS DISTINCT FROM true THEN
        RAISE EXCEPTION 'Hardened function did not claim a new synthetic event';
    END IF;

    claimed := public.claim_sowia_paypal_webhook_event_hardened(
        'synthetic-hardened-event-0001',
        'PAYMENT.CAPTURE.COMPLETED',
        'synthetic-hardened-resource-0001'
    );
    IF claimed IS DISTINCT FROM false THEN
        RAISE EXCEPTION 'Hardened function did not reject duplicate in-progress event';
    END IF;
END $$;

SELECT 'PASS: empty search_path, fully qualified references, restricted EXECUTE grants, and idempotent claim behavior verified' AS result;
