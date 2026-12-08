-- User-initiated reports of AI responses. Additive only.
-- Authenticated users may submit a report about their own conversation.
-- Report content is write-only for ordinary users; review access is reserved for
-- trusted server-side tooling using the service role (never expose it to clients).

create table if not exists public.sowia_ai_response_reports (
    id bigint generated always as identity primary key,
    user_id uuid not null references auth.users(id) on delete cascade,
    workspace_id text not null default 'personal'
        check (workspace_id in ('personal', 'professional')),
    session_id text not null check (char_length(session_id) between 1 and 128),
    reason text not null check (reason in (
        'unsafe_content',
        'sexual_content',
        'hate_or_harassment',
        'violence_or_self_harm',
        'privacy_violation',
        'other'
    )),
    details text null check (details is null or char_length(details) <= 1000),
    reported_content text not null check (char_length(reported_content) between 1 and 8000),
    status text not null default 'pending'
        check (status in ('pending', 'reviewing', 'resolved', 'dismissed')),
    created_at timestamptz not null default now()
);

create index if not exists sowia_ai_response_reports_created_at_idx
    on public.sowia_ai_response_reports (created_at desc);

create index if not exists sowia_ai_response_reports_status_created_idx
    on public.sowia_ai_response_reports (status, created_at desc);

alter table public.sowia_ai_response_reports enable row level security;

drop policy if exists sowia_ai_response_reports_insert_own
    on public.sowia_ai_response_reports;
create policy sowia_ai_response_reports_insert_own
    on public.sowia_ai_response_reports
    for insert to authenticated
    with check (
        user_id = (select auth.uid())
        and (workspace_id = 'personal' or public.sowia_has_professional_access())
    );

-- Users can submit only the report fields. They cannot read, update, delete,
-- or set internal review metadata (status, id, created_at).
revoke all on public.sowia_ai_response_reports from anon, authenticated, service_role;
grant insert (
    user_id,
    workspace_id,
    session_id,
    reason,
    details,
    reported_content
) on public.sowia_ai_response_reports to authenticated;
revoke all on sequence public.sowia_ai_response_reports_id_seq from anon, authenticated, service_role;
grant usage on sequence public.sowia_ai_response_reports_id_seq to authenticated;
-- Existing SOW IA administrators may review reports from the authenticated app.
-- Authorization uses app_metadata, which users cannot edit themselves.
create policy sowia_ai_response_reports_admin_select
    on public.sowia_ai_response_reports
    for select to authenticated
    using (
        coalesce((select auth.jwt() -> 'app_metadata' ->> 'sowia_admin'), 'false') = 'true'
        or coalesce((select auth.jwt() -> 'app_metadata' ->> 'role'), '') = 'admin'
    );

create policy sowia_ai_response_reports_admin_update
    on public.sowia_ai_response_reports
    for update to authenticated
    using (
        coalesce((select auth.jwt() -> 'app_metadata' ->> 'sowia_admin'), 'false') = 'true'
        or coalesce((select auth.jwt() -> 'app_metadata' ->> 'role'), '') = 'admin'
    )
    with check (
        coalesce((select auth.jwt() -> 'app_metadata' ->> 'sowia_admin'), 'false') = 'true'
        or coalesce((select auth.jwt() -> 'app_metadata' ->> 'role'), '') = 'admin'
    );

grant select on public.sowia_ai_response_reports to authenticated;
grant update (status) on public.sowia_ai_response_reports to authenticated;

-- Trusted server-side review can read reports and update their review status.
-- The service_role key must remain server-side and must never be shipped to Android.
grant select, update on public.sowia_ai_response_reports to service_role;

comment on table public.sowia_ai_response_reports is
    'User-submitted reports of SOW IA assistant responses; review is server-side only.';
