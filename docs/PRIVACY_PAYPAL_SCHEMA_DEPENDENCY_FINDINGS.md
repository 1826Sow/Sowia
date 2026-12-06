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

**Correction from the earlier repository search:** authoritative source DDL was subsequently recovered in PR #181, branch `feat/paypal-subscription-foundation`, file `supabase/migrations/202611090001_paypal_subscription_foundation.sql`. That migration creates the event table, enables RLS, revokes client table privileges, and defines the claim RPC. It also later replaces the initial status CHECK constraint to include `processing`. The complete migration is therefore internally consistent on that point.

PR #181 was last verified as open and unmerged. This source DDL is not part of current `main` on the evidence inspected, and it does not prove that the migration was deployed to any hosted Supabase project.

The later migrations `20261114000200_paypal_webhook_idempotency.sql`, `20261114000300_paypal_webhook_processing_lease.sql`, and `20261116134500_remove_duplicate_paypal_webhook_event_index.sql` assume the base event table exists. The last removes a duplicate event-ID index; the processing-lease migration adds `processing_started_at` and performs a backfill UPDATE. These migrations must be tested in their exact order against a disposable database.

### Deployment reconciliation remains open

- The SOWIA TEST migration history previously inspected did not include the PayPal foundation migration.
- The TEST catalog previously inspected did not contain `sowia_paypal_webhook_events` or `sowia_financial_transactions`.
- Production schema has not been inspected.
- The Edge Function on current `main` uses REST INSERT plus conditional PATCH for idempotent event claims; it does not call the claim RPC from PR #181.
- The PR migration's `SECURITY DEFINER SET search_path = public` requires a separate hardening review. This is a review item, not a finding of an exploitable vulnerability.

## Consequences for test harness

- The webhook base DDL is now available from PR #181 and has been reproduced in the ephemeral PostgreSQL 16 probe. The focused lifecycle, stale/fresh lease, and 20-session conditional-claim tests passed.
- The harness does not yet cover the full PWH-01..PWH-18 matrix, real PostgREST behavior, hosted schema parity, or a full Edge Function crash/network-failure scenario.
- Do not infer deployment from source DDL or from a synthetic harness.
- Do not run the broad `FINALISATION_SOWIA.sql` script in a test harness without isolating and reviewing every dependency.

## Safety and execution status

- Repository inspection and isolated synthetic PostgreSQL tests only.
- No migration applied to Supabase; no hosted SQL DDL/DML executed in this investigation.
- No application data queried or changed.
- No secrets or service-role credentials read.
- No production project inspected.
- No PR merge, deployment, or change to `main`.
- Account-deletion implementation remains blocked pending authoritative schema reconciliation and a complete deletion/retention design.


## Follow-up — 2026-12-06 audit branch

The audit branch now contains an additive migration:
`20261109000300_paypal_webhook_foundation.sql`
which creates the two tables consumed by the Edge Function:
- `sowia_paypal_webhook_events` (server-only event receipts, including the `processing` state);
- `sowia_paypal_subscription_blocks` (server-only subscription blocks).

This closes the missing-source-migration gap on the audit branch only. It does **not** establish that the migration is applied to Supabase TEST or Production. The TEST migration history must be checked after a separately approved application; Production remains untouched.

The webhook implementation was also hardened on the audit branch:
- a first activation or update without an existing subscription row stays blocked;
- only a verified `PAYMENT.SALE.COMPLETED` event whose latest PayPal payment matches the catalog amount and EUR currency can establish or restore access;
- activation status alone cannot remove a subscription block;
- Live catalog registration now requires the existing PayPal product ID because `sowia_paypal_catalog.paypal_product_id` is non-null.

The browser-return path in `paypal_subscriptions.py` now performs read-only reconciliation and returns `awaiting_verified_webhook`; it does not persist an active subscription.

Validation on the audit branch: the PayPal-specific Python suite and Deno format/type-check passed on commit `0b119c5d98d6c498b22ab437acacf2783f15683d` before the final schema-migration/test addition. The full CI for the latest branch commit is still being checked. No hosted migration, Edge Function deployment, payment, merge, or production change was performed.
