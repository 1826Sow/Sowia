-- ROLLBACK ONLY for migration 20261206000200_global_outbound_rate_limits.sql.
-- Run only if that migration has been applied and the rate-limit objects are confirmed present.
-- This restores the exact pre-migration definitions observed on Supabase TEST on 2026-12-06.
-- It intentionally discards rate-limit event history when dropping sowia_private.
-- Do not run against production without a separate reviewed production rollback plan.

BEGIN;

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

DROP SCHEMA sowia_private CASCADE;

COMMIT;
