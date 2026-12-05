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


## Addendum — webhook foundation DDL recovered (2026-12-05)

The missing source has now been located in the historical GitHub branch `feat/paypal-subscription-foundation`, PR #181 (still open and not merged at the time of review):

- Source migration: `supabase/migrations/202611090001_paypal_subscription_foundation.sql`
- Companion block-table migration: `supabase/migrations/202611090002_paypal_subscription_blocks.sql`
- PR: https://github.com/1826Sow/Sowia/pull/181

The first migration creates `sowia_paypal_webhook_events`, enables RLS, revokes `anon` and `authenticated` table privileges, and defines `claim_sowia_paypal_webhook_event(text,text,text)`. The function is `SECURITY DEFINER`, uses `search_path = public`, revokes execution from `public`, `anon`, and `authenticated`, and grants execution to `service_role`.

This resolves the source-code dependency gap, but not deployment provenance. The migration is not in current `main`, and the earlier read-only SOWIA TEST catalog/migration-history check did not find the event table or this foundation migration. Do not infer that production has or has not applied it.

### Revised go/no-go

- **Source DDL lookup:** complete.
- **Dependency closure for a faithful harness:** still requires review of the exact entitlement base schema and the companion subscription-block table, plus the later processing-lease migration.
- **Execution:** still NO-GO until a disposable local PostgreSQL instance is positively identified and guarded. No hosted Supabase project may be substituted.

### Required isolated tests before any deployment discussion

1. **Database guard:** refuse to run unless the database is explicitly named for the disposable harness; verify local/loopback connection and record PostgreSQL version.
2. **Privileges:** prove `anon` and `authenticated` cannot SELECT/INSERT/UPDATE/DELETE the event table and cannot execute the claim RPC; prove only the intended server role can execute it.
3. **Function hardening:** review the `SECURITY DEFINER` owner, fully qualified object references, effective search path, and default privileges. The current `search_path = public` is a review item, not an accepted security conclusion.
4. **Input validation:** reject null, empty, and overlong event IDs; test null/overlong event type and resource ID behavior as well.
5. **Atomic claim:** first claim succeeds; a duplicate while processing returns false; a processed/ignored event cannot be reclaimed; a failed event can be reclaimed according to the intended retry policy.
6. **Concurrency:** two concurrent sessions claiming the same event must produce exactly one successful claim.
7. **State constraints:** only documented statuses are accepted; `processing` is accepted after the status-constraint extension; invalid values fail.
8. **Lease recovery:** test stale processing rows and concurrent recovery using synthetic timestamps, without modifying production data.
9. **RLS and service access:** verify RLS is enabled and client roles have no policies/grants; separately verify the intended server role can perform the required operations.
10. **Retention/deletion interaction:** determine a documented retention period for webhook receipts and ensure account deletion does not erase operational/financial evidence contrary to approved retention rules.

All tests must use synthetic event IDs and synthetic user UUIDs, with transaction rollback or a newly created disposable database. Do not disable RLS, triggers, constraints, or permissions to make a test pass. Do not run the historical migration against any connected Supabase project.

