-- Index the report owner foreign key for account deletion cascades and owner-scoped maintenance.
-- Additive only; no row data or permissions are changed.
create index if not exists sowia_ai_response_reports_user_id_idx
    on public.sowia_ai_response_reports (user_id);
