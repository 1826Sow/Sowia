-- Safe public projection for the GLOBAL directory.
-- Do not grant anon access to the private source table: it contains user IDs
-- and verification evidence. This cache contains only fields already intended
-- for the public directory and is maintained transactionally by a private trigger.

CREATE TABLE IF NOT EXISTS public.sowia_global_profiles_public_cache AS
SELECT
    public_id,
    display_name,
    app_name,
    organization,
    country,
    languages,
    website,
    short_description,
    verification_status,
    professional_sectors,
    specialties
FROM public.sowia_global_profiles
WHERE false;

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conrelid = 'public.sowia_global_profiles_public_cache'::regclass
          AND contype = 'p'
    ) THEN
        ALTER TABLE public.sowia_global_profiles_public_cache
            ALTER COLUMN public_id SET NOT NULL;
        ALTER TABLE public.sowia_global_profiles_public_cache
            ADD CONSTRAINT sowia_global_profiles_public_cache_pkey PRIMARY KEY (public_id);
    END IF;
END
$$;

ALTER TABLE public.sowia_global_profiles_public_cache ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS sowia_global_profiles_public_cache_read
    ON public.sowia_global_profiles_public_cache;
CREATE POLICY sowia_global_profiles_public_cache_read
    ON public.sowia_global_profiles_public_cache
    FOR SELECT TO anon, authenticated
    USING (true);

REVOKE ALL ON TABLE public.sowia_global_profiles_public_cache
    FROM PUBLIC, anon, authenticated;
GRANT SELECT ON TABLE public.sowia_global_profiles_public_cache
    TO anon, authenticated;

CREATE OR REPLACE FUNCTION sowia_private.sync_global_profiles_public_cache()
RETURNS trigger
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog, public
AS $function$
BEGIN
    IF TG_OP = 'DELETE' THEN
        DELETE FROM public.sowia_global_profiles_public_cache
        WHERE public_id = OLD.public_id;
        RETURN OLD;
    END IF;

    IF TG_OP = 'UPDATE' AND OLD.public_id IS DISTINCT FROM NEW.public_id THEN
        DELETE FROM public.sowia_global_profiles_public_cache
        WHERE public_id = OLD.public_id;
    END IF;

    IF NEW.is_published IS TRUE
       AND NEW.verification_status <> 'suspended' THEN
        INSERT INTO public.sowia_global_profiles_public_cache (
            public_id, display_name, app_name, organization, country,
            languages, website, short_description, verification_status,
            professional_sectors, specialties
        ) VALUES (
            NEW.public_id, NEW.display_name, NEW.app_name, NEW.organization,
            NEW.country, NEW.languages, NEW.website, NEW.short_description,
            NEW.verification_status, NEW.professional_sectors, NEW.specialties
        )
        ON CONFLICT (public_id) DO UPDATE SET
            display_name = EXCLUDED.display_name,
            app_name = EXCLUDED.app_name,
            organization = EXCLUDED.organization,
            country = EXCLUDED.country,
            languages = EXCLUDED.languages,
            website = EXCLUDED.website,
            short_description = EXCLUDED.short_description,
            verification_status = EXCLUDED.verification_status,
            professional_sectors = EXCLUDED.professional_sectors,
            specialties = EXCLUDED.specialties;
    ELSE
        DELETE FROM public.sowia_global_profiles_public_cache
        WHERE public_id = NEW.public_id;
    END IF;

    RETURN NEW;
END
$function$;

REVOKE ALL ON FUNCTION sowia_private.sync_global_profiles_public_cache()
    FROM PUBLIC, anon, authenticated, service_role;

DROP TRIGGER IF EXISTS sowia_global_profiles_public_cache_sync
    ON public.sowia_global_profiles;
CREATE TRIGGER sowia_global_profiles_public_cache_sync
AFTER INSERT OR UPDATE OR DELETE ON public.sowia_global_profiles
FOR EACH ROW
EXECUTE FUNCTION sowia_private.sync_global_profiles_public_cache();

-- Initial backfill: only currently published, non-suspended profiles.
INSERT INTO public.sowia_global_profiles_public_cache (
    public_id, display_name, app_name, organization, country,
    languages, website, short_description, verification_status,
    professional_sectors, specialties
)
SELECT
    public_id, display_name, app_name, organization, country,
    languages, website, short_description, verification_status,
    professional_sectors, specialties
FROM public.sowia_global_profiles
WHERE is_published IS TRUE
  AND verification_status <> 'suspended'
ON CONFLICT (public_id) DO UPDATE SET
    display_name = EXCLUDED.display_name,
    app_name = EXCLUDED.app_name,
    organization = EXCLUDED.organization,
    country = EXCLUDED.country,
    languages = EXCLUDED.languages,
    website = EXCLUDED.website,
    short_description = EXCLUDED.short_description,
    verification_status = EXCLUDED.verification_status,
    professional_sectors = EXCLUDED.professional_sectors,
    specialties = EXCLUDED.specialties;

CREATE OR REPLACE VIEW public.sowia_global_profiles_public
WITH (security_barrier = true, security_invoker = true)
AS
SELECT
    public_id,
    display_name,
    app_name,
    organization,
    country,
    languages,
    website,
    short_description,
    verification_status,
    professional_sectors,
    specialties
FROM public.sowia_global_profiles_public_cache;

GRANT SELECT ON public.sowia_global_profiles_public TO anon, authenticated;
