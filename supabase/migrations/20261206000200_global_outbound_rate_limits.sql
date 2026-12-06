-- GLOBAL outbound rate limiting (proposal for isolated audit branch).
-- NOT applied to any Supabase project.
-- Atomic actor/action quotas: Connect 5/hour + 20/24h; project invites 10/hour + 30/24h.
-- Only successful outbound attempts are counted; transaction rollback removes the event if
-- the protected business operation later fails.

-- Fail closed if the schema already exists; review ownership/ACLs instead of reusing it.
CREATE SCHEMA sowia_private;
REVOKE ALL ON SCHEMA sowia_private FROM PUBLIC, anon, authenticated;

CREATE TABLE sowia_private.global_outbound_rate_events (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    actor_id uuid NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
    action_key text NOT NULL CHECK (action_key IN ('global_connect_request', 'global_project_invite')),
    created_at timestamptz NOT NULL DEFAULT pg_catalog.clock_timestamp()
);

CREATE INDEX global_outbound_rate_events_actor_action_time_idx
    ON sowia_private.global_outbound_rate_events (actor_id, action_key, created_at DESC);
CREATE INDEX global_outbound_rate_events_created_at_idx
    ON sowia_private.global_outbound_rate_events (created_at);

ALTER TABLE sowia_private.global_outbound_rate_events ENABLE ROW LEVEL SECURITY;
ALTER TABLE sowia_private.global_outbound_rate_events FORCE ROW LEVEL SECURITY;
REVOKE ALL ON TABLE sowia_private.global_outbound_rate_events FROM PUBLIC, anon, authenticated;

CREATE OR REPLACE FUNCTION sowia_private.enforce_global_outbound_rate_limit(p_action text)
RETURNS void
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path TO ''
AS $function$
DECLARE
    v_actor uuid := auth.uid();
    v_hour_count integer;
    v_day_count integer;
    v_hour_limit integer;
    v_day_limit integer;
    v_now timestamptz := pg_catalog.clock_timestamp();
BEGIN
    IF v_actor IS NULL THEN
        RAISE EXCEPTION 'Authentication required' USING ERRCODE = '28000';
    END IF;

    IF p_action = 'global_connect_request' THEN
        v_hour_limit := 5;
        v_day_limit := 20;
    ELSIF p_action = 'global_project_invite' THEN
        v_hour_limit := 10;
        v_day_limit := 30;
    ELSE
        RAISE EXCEPTION 'Unsupported rate-limit action' USING ERRCODE = '22023';
    END IF;

    -- Serialize concurrent actions for the same actor and action.
    PERFORM pg_catalog.pg_advisory_xact_lock(
        pg_catalog.hashtextextended(v_actor::text || ':' || p_action, 0)
    );

    SELECT pg_catalog.count(*)::integer
      INTO v_hour_count
      FROM sowia_private.global_outbound_rate_events e
     WHERE e.actor_id = v_actor
       AND e.action_key = p_action
       AND e.created_at > v_now - interval '1 hour';

    SELECT pg_catalog.count(*)::integer
      INTO v_day_count
      FROM sowia_private.global_outbound_rate_events e
     WHERE e.actor_id = v_actor
       AND e.action_key = p_action
       AND e.created_at > v_now - interval '24 hours';

    IF v_hour_count >= v_hour_limit OR v_day_count >= v_day_limit THEN
        RAISE EXCEPTION 'Rate limit exceeded for %', p_action
            USING ERRCODE = 'P0001',
                  HINT = 'Please wait before creating another outbound request.';
    END IF;

    INSERT INTO sowia_private.global_outbound_rate_events (actor_id, action_key, created_at)
    VALUES (v_actor, p_action, v_now);

END;
$function$;

REVOKE ALL ON FUNCTION sowia_private.enforce_global_outbound_rate_limit(text)
    FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION sowia_private.enforce_global_outbound_rate_limit(text)
    TO service_role;

-- Preserve existing validation/authorization logic and add only the atomic quota gate.
CREATE OR REPLACE FUNCTION public.sowia_global_connect_request(p_public_id text, p_message text)
RETURNS uuid
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path TO ''
AS $function$
DECLARE
    v_sender_profile uuid;
    v_recipient_profile uuid;
    v_recipient uuid;
    v_request uuid;
    v_message text := pg_catalog.btrim(coalesce(p_message, ''));
BEGIN
    IF auth.uid() IS NULL THEN
        RAISE EXCEPTION 'Authentication required';
    END IF;

    PERFORM sowia_private.enforce_global_outbound_rate_limit('global_connect_request');

    IF pg_catalog.char_length(v_message) < 10 OR pg_catalog.char_length(v_message) > 1000 THEN
        RAISE EXCEPTION 'Message must contain 10 to 1000 characters';
    END IF;

    SELECT id INTO v_sender_profile
      FROM public.sowia_global_profiles
     WHERE user_id = auth.uid() AND is_published = true
       AND verification_status <> 'suspended'
     LIMIT 1;
    IF v_sender_profile IS NULL THEN
        RAISE EXCEPTION 'Publish your own GLOBAL ID profile before contacting partners';
    END IF;

    SELECT id, user_id INTO v_recipient_profile, v_recipient
      FROM public.sowia_global_profiles
     WHERE public_id = p_public_id AND is_published = true
       AND verification_status <> 'suspended'
     LIMIT 1;
    IF v_recipient_profile IS NULL OR v_recipient = auth.uid() THEN
        RAISE EXCEPTION 'Target profile is unavailable';
    END IF;

    INSERT INTO public.sowia_global_connection_requests
        (requester_id, recipient_id, requester_profile_id, recipient_profile_id, message)
    VALUES (auth.uid(), v_recipient, v_sender_profile, v_recipient_profile, v_message)
    RETURNING id INTO v_request;
    RETURN v_request;
END;
$function$;

CREATE OR REPLACE FUNCTION public.sowia_global_project_invite(
    p_project_id uuid,
    p_public_id text,
    p_role text DEFAULT 'contributor'::text
)
RETURNS uuid
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path TO ''
AS $function$
DECLARE
    v_target uuid;
    v_member uuid;
BEGIN
    IF auth.uid() IS NULL THEN
        RAISE EXCEPTION 'Authentication required';
    END IF;
    IF p_role NOT IN ('coordinator', 'contributor', 'observer') THEN
        RAISE EXCEPTION 'Invalid role';
    END IF;

    IF NOT (
        EXISTS (
            SELECT 1 FROM public.sowia_global_projects p
             WHERE p.id = p_project_id AND p.owner_id = auth.uid()
        )
        OR EXISTS (
            SELECT 1 FROM public.sowia_global_project_members m
             WHERE m.project_id = p_project_id
               AND m.user_id = auth.uid()
               AND m.status = 'accepted'
               AND m.role IN ('owner', 'coordinator')
        )
    ) THEN
        RAISE EXCEPTION 'Project invitation not permitted';
    END IF;

    SELECT user_id INTO v_target
      FROM public.sowia_global_profiles
     WHERE public_id = p_public_id AND is_published = true
       AND verification_status <> 'suspended'
     LIMIT 1;
    IF v_target IS NULL OR v_target = auth.uid() THEN
        RAISE EXCEPTION 'Target profile unavailable';
    END IF;

    PERFORM sowia_private.enforce_global_outbound_rate_limit('global_project_invite');

    INSERT INTO public.sowia_global_project_members
        (project_id, user_id, role, status, invited_by)
    VALUES (p_project_id, v_target, p_role, 'pending', auth.uid())
    ON CONFLICT (project_id, user_id) DO UPDATE
       SET role = EXCLUDED.role,
           status = 'pending',
           invited_by = auth.uid(),
           updated_at = pg_catalog.now()
    RETURNING id INTO v_member;

    INSERT INTO public.sowia_global_project_audit
        (project_id, actor_id, event_type, details)
    VALUES (p_project_id, auth.uid(), 'member_invited',
            pg_catalog.jsonb_build_object('role', p_role));

    UPDATE public.sowia_global_projects
       SET status = 'invited', updated_at = pg_catalog.now()
     WHERE id = p_project_id AND status = 'draft';

    RETURN v_member;
END;
$function$;

-- Retention cleanup is deliberately separated from user-facing RPCs to avoid
-- unbounded DELETE work and lock contention during normal requests.
CREATE OR REPLACE FUNCTION sowia_private.purge_global_outbound_rate_events(p_batch_size integer DEFAULT 500)
RETURNS integer
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path TO ''
AS $function$
DECLARE
    v_deleted integer;
BEGIN
    IF p_batch_size < 1 OR p_batch_size > 5000 THEN
        RAISE EXCEPTION 'Invalid purge batch size';
    END IF;

    WITH expired AS (
        SELECT id
          FROM sowia_private.global_outbound_rate_events
         WHERE created_at < pg_catalog.clock_timestamp() - interval '30 days'
         ORDER BY created_at
         LIMIT p_batch_size
         FOR UPDATE SKIP LOCKED
    )
    DELETE FROM sowia_private.global_outbound_rate_events e
     USING expired
     WHERE e.id = expired.id;

    GET DIAGNOSTICS v_deleted = ROW_COUNT;
    RETURN v_deleted;
END;
$function$;

REVOKE ALL ON FUNCTION sowia_private.purge_global_outbound_rate_events(integer)
    FROM PUBLIC, anon, authenticated, service_role;

-- No direct table or helper grants are given to client roles or service_role.
-- Existing authenticated RPC grants and all RLS policies remain unchanged.
-- No response/cancel RPC is throttled. Do not apply until this proposal is reviewed
-- against the exact TEST schema and exercised by the regression suite.
