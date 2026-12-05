# SOW IA — Local PostgreSQL harness prerequisites

Date: 2026-12-05
Branch: `feature/privacy-account-rights`

## Purpose

Define a safe, reproducible prerequisite review before running account-deletion constraint tests against a disposable PostgreSQL instance. This document is not a migration script and must not be executed.

## Reviewed repository migrations

### Subscription and PayPal catalog

- `20261109000100_sowia_subscriptions.sql`
  - Creates `public.sowia_subscriptions`.
  - References `auth.users(id)` with `ON DELETE CASCADE`.
  - Enables RLS and permits authenticated owner SELECT only.
  - Comments specify that writes are server/service-role only.
- `20261109000200_sowia_paypal_catalog.sql`
  - Creates `public.sowia_paypal_catalog`.
  - Enables RLS and intentionally defines no client policies.
- `20261114000200_paypal_webhook_idempotency.sql`
  - Alters `sowia_subscriptions`.
  - Adds a unique index on `sowia_paypal_webhook_events(event_id)`.
  - Depends on the webhook-events table already existing.
- `20261114000300_paypal_webhook_processing_lease.sql`
  - Adds a processing timestamp to `sowia_paypal_webhook_events`.
  - Contains an UPDATE backfill for existing processing rows.
  - Must only be considered for synthetic local data in a disposable harness.

### Financial ledger

- `20261110000100_sowia_financial_ledger.sql`
  - Creates `sowia_financial_transactions` with an Auth-user FK using `ON DELETE CASCADE`.
  - Enables RLS and grants authenticated SELECT only.
  - Creates a PayPal refund-limit trigger.
- `20261111000100_paypal_billing_ledger_link.sql`
  - Adds nullable `paypal_subscription_id` and an index.
- `20261116130000_align_paypal_financial_schema.sql`
  - Adds amount/currency columns to `sowia_entitlements`.
  - Also adds `paypal_subscription_id` to the financial table.
  - Depends on those base tables already existing.

## Dependency gaps that must be resolved before execution

1. The source migration creating `sowia_paypal_webhook_events` was not identified in this focused review. Locate and inspect its exact creation migration before considering either webhook migration.
2. The source migration creating `sowia_entitlements` must be identified before considering the schema-alignment migration.
3. Supabase TEST migration history does not list the financial migration versions reviewed above, and the earlier TEST catalog audit did not find `sowia_financial_transactions`. Do not infer deployment from repository presence.
4. Production migration/schema state has not been inspected in this task. No production conclusion is made.
5. The local harness needs a minimal, synthetic `auth.users` substitute only if the selected migrations can be adapted faithfully without changing the semantics under test. Prefer a disposable Supabase-compatible local stack if available; do not silently rewrite FK behavior.

## Safe harness rules

- Use a disposable local database/container, never a hosted Supabase project.
- Use only fabricated UUIDs and synthetic records; no production exports, secrets, access tokens, or real personal data.
- Keep the database isolated from external network access where practical.
- Run each scenario inside a transaction and roll back; separately test expected constraint failures with savepoints.
- Never disable RLS, triggers, foreign keys, or immutable-ledger protections to make a test pass.
- Do not use service-role credentials from any connected project.
- Record PostgreSQL version, migration inputs, exact commands, and outcomes.
- If Docker/PostgreSQL is unavailable, stop at documentation and report the limitation; do not substitute a remote database.

## Current status

- Source files listed above: inspected from repository `main`.
- Complete dependency closure: **not yet established**.
- Local PostgreSQL/Docker availability: **not checked in this task**.
- SQL execution: **not performed**.
- Supabase migrations, data, secrets, and production: **untouched**.
- App code, PDF import, Render configuration, and `main`: **untouched**.

## Go/no-go

**NO-GO for executing the migration chain** until the missing base migrations for webhook events and entitlements are located and reviewed, and the local disposable database environment is positively identified.
