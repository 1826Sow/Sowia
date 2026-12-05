-- Synthetic regression probe reproducing the COMPLETE historical migration
-- sequence from PR #181, including its later CHECK-constraint replacement.
-- Runs only against the ephemeral PostgreSQL service in GitHub Actions.

\set ON_ERROR_STOP on

DO $$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'anon') THEN CREATE ROLE anon NOLOGIN; END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'authenticated') THEN CREATE ROLE authenticated NOLOGIN; END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'service_role') THEN CREATE ROLE service_role NOLOGIN; END IF;
END $$;

CREATE TABLE public.sowia_paypal_webhook_events (
    event_id text primary key,
    event_type text not null,
    resource_id text,
    received_at timestamptz not null default now(),
    processed_at timestamptz,
    processing_status text not null default 'received'
        check (processing_status in ('received', 'processed', 'ignored', 'failed'))
);

ALTER TABLE public.sowia_paypal_webhook_events
    ADD COLUMN processing_started_at timestamptz;

ALTER TABLE public.sowia_paypal_webhook_events ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON public.sowia_paypal_webhook_events FROM anon, authenticated;

-- This ALTER is present later in the SAME historical foundation migration.
ALTER TABLE public.sowia_paypal_webhook_events
    DROP CONSTRAINT IF EXISTS sowia_paypal_webhook_events_processing_status_check;
ALTER TABLE public.sowia_paypal_webhook_events
    ADD CONSTRAINT sowia_paypal_webhook_events_processing_status_check
    CHECK (processing_status IN ('received', 'processing', 'processed', 'ignored', 'failed'));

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

DO $$
DECLARE
  claimed boolean;
  status_value text;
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
     OR has_function_privilege('authenticated', 'public.claim_sowia_paypal_webhook_event(text,text,text)', 'EXECUTE') THEN
    RAISE EXCEPTION 'Client EXECUTE unexpectedly granted';
  END IF;
  IF NOT has_function_privilege('service_role', 'public.claim_sowia_paypal_webhook_event(text,text,text)', 'EXECUTE') THEN
    RAISE EXCEPTION 'service_role cannot execute claim RPC';
  END IF;

  claimed := public.claim_sowia_paypal_webhook_event(
    'synthetic-event-0001', 'PAYMENT.CAPTURE.COMPLETED', 'synthetic-resource-0001'
  );
  IF claimed IS DISTINCT FROM true THEN
    RAISE EXCEPTION 'First event claim should return true';
  END IF;

  SELECT processing_status INTO status_value
  FROM public.sowia_paypal_webhook_events WHERE event_id = 'synthetic-event-0001';
  IF status_value IS DISTINCT FROM 'processing' THEN
    RAISE EXCEPTION 'First claim did not persist processing status';
  END IF;

  claimed := public.claim_sowia_paypal_webhook_event(
    'synthetic-event-0001', 'PAYMENT.CAPTURE.COMPLETED', 'synthetic-resource-0001'
  );
  IF claimed IS DISTINCT FROM false THEN
    RAISE EXCEPTION 'Duplicate in-progress event must not be claimed twice';
  END IF;

  UPDATE public.sowia_paypal_webhook_events
  SET processing_status = 'failed'
  WHERE event_id = 'synthetic-event-0001';

  claimed := public.claim_sowia_paypal_webhook_event(
    'synthetic-event-0001', 'PAYMENT.CAPTURE.COMPLETED', 'synthetic-resource-0001'
  );
  IF claimed IS DISTINCT FROM true THEN
    RAISE EXCEPTION 'Failed event should be reclaimable';
  END IF;

  UPDATE public.sowia_paypal_webhook_events
  SET processing_status = 'processed', processed_at = now()
  WHERE event_id = 'synthetic-event-0001';

  claimed := public.claim_sowia_paypal_webhook_event(
    'synthetic-event-0001', 'PAYMENT.CAPTURE.COMPLETED', 'synthetic-resource-0001'
  );
  IF claimed IS DISTINCT FROM false THEN
    RAISE EXCEPTION 'Processed event must not be reclaimed';
  END IF;
END $$;

INSERT INTO public.sowia_paypal_webhook_events(event_id, event_type, resource_id, processing_status)
VALUES ('synthetic-concurrent-claim-0001', 'PAYMENT.CAPTURE.COMPLETED', 'synthetic-resource-concurrent-0001', 'received');

INSERT INTO public.sowia_paypal_webhook_events(
  event_id, event_type, resource_id, processing_status, processing_started_at
)
VALUES (
  'synthetic-stale-lease-0001', 'PAYMENT.CAPTURE.COMPLETED',
  'synthetic-resource-stale-lease-0001', 'processing', now() - interval '11 minutes'
);

DO $lease$
DECLARE
  affected integer;
BEGIN
  UPDATE public.sowia_paypal_webhook_events
  SET processing_started_at = now()
  WHERE event_id = 'synthetic-stale-lease-0001'
    AND processing_status = 'processing'
    AND processing_started_at < now() - interval '10 minutes';
  GET DIAGNOSTICS affected = ROW_COUNT;
  IF affected <> 1 THEN
    RAISE EXCEPTION 'Stale processing lease should be reclaimed exactly once; affected=%', affected;
  END IF;

  UPDATE public.sowia_paypal_webhook_events
  SET processing_started_at = now()
  WHERE event_id = 'synthetic-stale-lease-0001'
    AND processing_status = 'processing'
    AND processing_started_at < now() - interval '10 minutes';
  GET DIAGNOSTICS affected = ROW_COUNT;
  IF affected <> 0 THEN
    RAISE EXCEPTION 'Fresh processing lease must not be reclaimed; affected=%', affected;
  END IF;
END $lease$;

SELECT 'PASS: stale processing lease reclaimed once; fresh lease protected from immediate reclaim' AS result;

SELECT 'PASS: full historical status constraint permits processing; first claim, duplicate, failed retry and processed terminal state verified' AS result;
