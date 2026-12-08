-- Allow existing SOW IA administrators to review AI response reports in-app.
-- app_metadata is server-managed; ordinary users cannot grant themselves this claim.

drop policy if exists sowia_ai_response_reports_admin_select
    on public.sowia_ai_response_reports;
create policy sowia_ai_response_reports_admin_select
    on public.sowia_ai_response_reports
    for select to authenticated
    using (
        coalesce((select auth.jwt() -> 'app_metadata' ->> 'sowia_admin'), 'false') = 'true'
        or coalesce((select auth.jwt() -> 'app_metadata' ->> 'role'), '') = 'admin'
    );

drop policy if exists sowia_ai_response_reports_admin_update
    on public.sowia_ai_response_reports;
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
