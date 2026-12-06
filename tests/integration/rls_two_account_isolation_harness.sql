-- Synthetic two-account RLS isolation regression harness.
-- Runs ONLY in the ephemeral PostgreSQL service created by GitHub Actions.
-- No Supabase credentials, production schema, or real user data are used.

\set ON_ERROR_STOP on

CREATE SCHEMA IF NOT EXISTS auth;
DO $role_setup$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_catalog.pg_roles WHERE rolname = 'anon') THEN
    CREATE ROLE anon NOLOGIN;
  END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_catalog.pg_roles WHERE rolname = 'authenticated') THEN
    CREATE ROLE authenticated NOLOGIN;
  END IF;
END
$role_setup$;

CREATE FUNCTION auth.uid()
RETURNS uuid
LANGUAGE sql
STABLE
AS $$
  SELECT nullif(current_setting('request.jwt.claim.sub', true), '')::uuid
$$;

CREATE TABLE public.harness_private_items (
  id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  owner_id uuid NOT NULL,
  payload text NOT NULL
);
ALTER TABLE public.harness_private_items ENABLE ROW LEVEL SECURITY;
CREATE POLICY private_select_own ON public.harness_private_items
  FOR SELECT TO authenticated USING (owner_id = auth.uid());
CREATE POLICY private_insert_own ON public.harness_private_items
  FOR INSERT TO authenticated WITH CHECK (owner_id = auth.uid());
CREATE POLICY private_update_own ON public.harness_private_items
  FOR UPDATE TO authenticated USING (owner_id = auth.uid())
  WITH CHECK (owner_id = auth.uid());
CREATE POLICY private_delete_own ON public.harness_private_items
  FOR DELETE TO authenticated USING (owner_id = auth.uid());
GRANT USAGE ON SCHEMA public, auth TO authenticated;
GRANT EXECUTE ON FUNCTION auth.uid() TO authenticated;
GRANT SELECT, INSERT, UPDATE, DELETE ON public.harness_private_items TO authenticated;
GRANT USAGE, SELECT ON SEQUENCE public.harness_private_items_id_seq TO authenticated;

CREATE TABLE public.harness_shared_items (
  id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  owner_id uuid NOT NULL,
  participant_id uuid NOT NULL,
  payload text NOT NULL
);
ALTER TABLE public.harness_shared_items ENABLE ROW LEVEL SECURITY;
CREATE POLICY shared_select_participants ON public.harness_shared_items
  FOR SELECT TO authenticated
  USING (owner_id = auth.uid() OR participant_id = auth.uid());
CREATE POLICY shared_insert_owner ON public.harness_shared_items
  FOR INSERT TO authenticated WITH CHECK (owner_id = auth.uid());
CREATE POLICY shared_update_owner ON public.harness_shared_items
  FOR UPDATE TO authenticated USING (owner_id = auth.uid())
  WITH CHECK (owner_id = auth.uid());
CREATE POLICY shared_delete_owner ON public.harness_shared_items
  FOR DELETE TO authenticated USING (owner_id = auth.uid());
GRANT SELECT, INSERT, UPDATE, DELETE ON public.harness_shared_items TO authenticated;
GRANT USAGE, SELECT ON SEQUENCE public.harness_shared_items_id_seq TO authenticated;

-- Seed synthetic records as the harness administrator.
INSERT INTO public.harness_private_items(owner_id, payload) VALUES
  ('aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa', 'private-A'),
  ('bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb', 'private-B');
INSERT INTO public.harness_shared_items(owner_id, participant_id, payload) VALUES
  ('aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa', 'bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb', 'shared-A-to-B'),
  ('cccccccc-cccc-4ccc-8ccc-cccccccccccc', 'cccccccc-cccc-4ccc-8ccc-cccccccccccc', 'shared-C-only');

-- Account A: sees only its private row; can see its shared row; cannot see B's private row.
SET ROLE authenticated;
SELECT set_config('request.jwt.claim.sub', 'aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa', false);
DO $$
BEGIN
  IF (SELECT count(*) FROM public.harness_private_items) <> 1 THEN
    RAISE EXCEPTION 'A must see exactly one private row';
  END IF;
  IF NOT EXISTS (SELECT 1 FROM public.harness_private_items WHERE payload = 'private-A') THEN
    RAISE EXCEPTION 'A cannot see its own private row';
  END IF;
  IF EXISTS (SELECT 1 FROM public.harness_private_items WHERE payload = 'private-B') THEN
    RAISE EXCEPTION 'A can see B private data';
  END IF;
  IF (SELECT count(*) FROM public.harness_shared_items) <> 1 THEN
    RAISE EXCEPTION 'A must see exactly its owned shared row';
  END IF;
  IF (SELECT count(*) FROM public.harness_private_items
      WHERE owner_id = 'bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb') <> 0 THEN
    RAISE EXCEPTION 'A can query B private data';
  END IF;
END $$;

-- A must not be able to delete B's private record (RLS filters it out).
WITH deleted AS (
  DELETE FROM public.harness_private_items
  WHERE owner_id = 'bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb'
  RETURNING id
)
SELECT CASE WHEN count(*) = 0 THEN 'PASS: A cannot delete B private row'
            ELSE pg_catalog.set_config('harness.failure', 'A deleted B row', false) END
FROM deleted;

-- Account B: can read a shared row addressed to B, but cannot delete its owner's row.
SELECT set_config('request.jwt.claim.sub', 'bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb', false);
DO $$
BEGIN
  IF (SELECT count(*) FROM public.harness_private_items) <> 1 THEN
    RAISE EXCEPTION 'B must see exactly one private row';
  END IF;
  IF NOT EXISTS (SELECT 1 FROM public.harness_shared_items WHERE payload = 'shared-A-to-B') THEN
    RAISE EXCEPTION 'B must be able to read the shared row addressed to B';
  END IF;
  IF EXISTS (SELECT 1 FROM public.harness_shared_items WHERE payload = 'shared-C-only') THEN
    RAISE EXCEPTION 'B can see an unrelated shared row';
  END IF;
END $$;

WITH deleted AS (
  DELETE FROM public.harness_shared_items
  WHERE payload = 'shared-A-to-B'
  RETURNING id
)
SELECT CASE WHEN count(*) = 0 THEN 'PASS: B cannot delete A-owned shared row'
            ELSE pg_catalog.set_config('harness.failure', 'B deleted A shared row', false) END
FROM deleted;

-- B can delete its own private record.
WITH deleted AS (
  DELETE FROM public.harness_private_items
  WHERE payload = 'private-B'
  RETURNING id
)
SELECT CASE WHEN count(*) = 1 THEN 'PASS: B can delete its own private row'
            ELSE pg_catalog.set_config('harness.failure', 'B could not delete own row', false) END
FROM deleted;

RESET ROLE;

-- Admin-side integrity assertions after both sessions.
DO $$
BEGIN
  IF EXISTS (SELECT 1 FROM public.harness_private_items WHERE payload = 'private-B') THEN
    RAISE EXCEPTION 'B own deletion did not persist';
  END IF;
  IF NOT EXISTS (SELECT 1 FROM public.harness_private_items WHERE payload = 'private-A') THEN
    RAISE EXCEPTION 'A private row was unexpectedly deleted';
  END IF;
  IF NOT EXISTS (SELECT 1 FROM public.harness_shared_items WHERE payload = 'shared-A-to-B') THEN
    RAISE EXCEPTION 'B unexpectedly deleted A-owned shared row';
  END IF;
END $$;

SELECT 'PASS: synthetic two-account private/shared RLS isolation checks completed' AS result;
