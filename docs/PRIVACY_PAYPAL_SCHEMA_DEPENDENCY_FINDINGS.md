# SOW IA — Missing PayPal schema dependency investigation

Date: 2026-12-05
Branch: `feature/privacy-account-rights`

## Findings

A repository-wide recursive tree listing and targeted source inspection were performed on `main`.

### `sowia_entitlements`

The base table definition was found in `supabase/FINALISATION_SOWIA.sql` (section 1, Premium access). It creates:

- `user_id` as primary key and FK to `auth.users(id) ON DELETE CASCADE`
- `status`, `provider`, `paypal_order_id`, `amount`, `currency`, `updated_at`
- RLS enabled, owner-only authenticated SELECT policy, authenticated SELECT grant

The standalone file `supabase_entitlements_migration.sql` is not a base-table creation migration: it alters an existing `sowia_entitlements` table to add PayPal metadata and an index. `supabase/FINALISATION_SOWIA.sql` is a broader finalisation script that also configures messages, memory, Storage policies and subscriptions; it is not safe to treat it as a narrowly scoped disposable-harness migration without dependency review.

### `sowia_paypal_webhook_events`

The table creation statement was **not found** in the repository migration directory or in the targeted SQL files inspected.

The Edge Function `supabase/functions/paypal-webhook/index.ts` does call the REST endpoint for `sowia_paypal_webhook_events` and uses fields including event ID and processing state. The repository contains later migrations that add a unique event-ID index and a processing lease column, but those are ALTER/INDEX operations and do not create the base table.

The migration `20261116134500_remove_duplicate_paypal_webhook_event_index.sql` drops an index on that table; it also assumes the table already exists.

Therefore the base table's authoritative DDL and complete column/constraint definitions remain unresolved. Do not invent a table definition from Edge Function usage or infer that the table is deployed.

## Consequences for test harness

- `sowia_entitlements` can be modeled from the base definition only after its full finalisation-script context and dependencies are reviewed; do not run the whole finalisation script in a test harness without isolating its sections and reviewing every dependency.
- Webhook-event migration tests remain blocked until the true base-table DDL is located from a trustworthy source (e.g. a verified historical migration, schema dump from a disposable/local project, or reviewed project history).
- The Supabase TEST migration history previously inspected does not include the repository PayPal/financial migration versions. The TEST catalog previously inspected did not contain `sowia_financial_transactions`.
- No claim is made about production schema state.

## Safety and execution status

- Repository inspection only; no files or schemas in Supabase were changed.
- No migration applied; no SQL DDL/DML executed.
- No application data queried or changed.
- No secrets or service-role credentials read.
- No production project inspected.
- Local PostgreSQL/Docker harness not run.
- Account-deletion implementation remains blocked pending authoritative schema reconciliation.
