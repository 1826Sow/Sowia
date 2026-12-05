-- Isolated regression probe for the exact historical webhook table constraint
-- and claim RPC from PR #181. Synthetic roles/data only; no hosted services.
\set ON_ERROR_STOP on

DO $$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'anon') THEN CREATE ROLE anon NOLOGIN; END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'authenticated') THEN CREATE ROLE authenticated NOLOGIN; END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'service_role') THEN CREATE ROLE service_role NOLOGIN; END IF;
END $$;

CREATE SCHEMA IF NOT EXISTS public;

CREATE TABLE public.sowia_paypal_webhook_events (
    event_id text primary key,
    event_type text not null,
    resource_id text,
    received_at timestamptz not null default now(),
    processed_at timestamptz,
    processing_status text not null default 'received'
        check (processing_status in ('received', 'processed', 'ignored', 'failed'))
);
ALTER TABLE public.sowia_paypal_webhook_events ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON public.sowia_paypal_webhook_events FROM anon, authenticated;

CREATE OR REPLACE FUNCTION public.claim_sowia_paypal_webhook_event(
    p_event_id text,
    p_event_type text,
    p_resource_id text
)
RETURNS boolean
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
DECLARE
    claimed_event_id text;
BEGIN
    IF p_event_id IS NULL OR length(p_event_id) < 1 OR length(p_event_id) > 200 THEN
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
           received_at = now(),
           processed_at = null
     WHERE public.sowia_paypal_webhook_events.processing_status IN ('received', 'failed')
    RETURNING event_id INTO claimed_event_id;

    RETURN claimed_event_id IS NOT NULL;
END;
$$;

REVOKE ALL ON FUNCTION public.claim_sowia_paypal_webhook_event(text, text, text)
    FROM public, anon, authenticated;
GRANT EXECUTE ON FUNCTION public.claim_sowia_paypal_webhook_event(text, text, text)
    TO service_role;

-- Verify the intended permission boundary.
DO $$
BEGIN
  IF NOT (SELECT relrowsecurity FROM pg_class WHERE oid = 'public.sowia_paypal_webhook_events'::regclass) THEN
    RAISE EXCEPTION 'RLS is not enabled';
  END IF;
  IF has_table_privilege('anon', 'public.sowia_paypal_webhook_events', 'SELECT')
     OR has_table_privilege('authenticated', 'public.sowia_paypal_webhook_events', 'SELECT')
     OR has_table_privilege('anon', 'public.sowia_paypal_webhook_events', 'INSERT')
     OR has_table_privilege('authenticated', 'public.sowia_paypal_webhook_events', 'INSERT') THEN
    RAISE EXCEPTION 'Client table privilege unexpectedly granted';
  END IF;
  IF has_function_privilege('anon', 'public.claim_sowia_paypal_webhook_event(text,text,text)', 'EXECUTE')
     OR has_function_privilege('authenticated', 'public.claim_sowia_paypal_webhook_event(text,text,text)', 'EXECUTE')
     OR has_function_privilege('public', 'public.claim_sowia_paypal_webhook_event(text,text,text)', 'EXECUTE') THEN
    RAISE EXCEPTION 'Client/public EXECUTE unexpectedly granted';
  END IF;
  IF NOT has_function_privilege('service_role', 'public.claim_sowia_paypal_webhook_event(text,text,text)', 'EXECUTE') THEN
    RAISE EXCEPTION 'service_role cannot execute claim RPC';
  END IF;
END $$;

-- Critical regression probe: the historical function inserts status=processing,
-- but the historical CHECK constraint does not permit that value.
-- Treat the expected constraint violation as a passing detection of the defect.
DO $$
DECLARE
  observed_check_violation boolean := false;
BEGIN
  BEGIN
    PERFORM public.claim_sowia_paypal_webhook_event(
      'synthetic-event-0001', 'PAYMENT.CAPTURE.COMPLETED', 'synthetic-resource-0001'
    );
  EXCEPTION WHEN check_violation THEN
    observed_check_violation := true;
  END;

  IF NOT observed_check_violation THEN
    RAISE EXCEPTION 'Expected CHECK violation was not observed; re-review source fixture';
  END IF;

  IF EXISTS (
    SELECT 1 FROM public.sowia_paypal_webhook_events
    WHERE event_id = 'synthetic-event-0001'
  ) THEN
    RAISE EXCEPTION 'Failed claim unexpectedly left a webhook row';
  END IF;
END $$;

SELECT 'PASS: client permissions are restricted; historical first-claim CHECK mismatch reproduced' AS result;
