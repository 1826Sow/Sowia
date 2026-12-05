# SOW IA — isolated PayPal webhook PostgreSQL test plan

Date: 2026-12-05
Working branch: `feature/privacy-account-rights`
Status: test design plus one focused synthetic PostgreSQL probe executed.

## Objective

Validate the historical PayPal webhook foundation from PR #181 in a disposable local PostgreSQL environment before any proposal to merge, migrate, or deploy it. The source is:

- PR #181: https://github.com/1826Sow/Sowia/pull/181
- `feat/paypal-subscription-foundation:supabase/migrations/202611090001_paypal_subscription_foundation.sql`
- Companion: `202611090002_paypal_subscription_blocks.sql`
- Later current-main changes to reconcile: `20261114000200_paypal_webhook_idempotency.sql`, `20261114000300_paypal_webhook_processing_lease.sql`, and `20261116134500_remove_duplicate_paypal_webhook_event_index.sql`.

This document is a test specification and execution record; the separate SQL probe is not a production migration.

## Preconditions — hard stop conditions

- A disposable PostgreSQL instance must be positively identified; no hosted Supabase project is permitted.
- Database name must be an explicit harness-only name such as `sowia_privacy_harness`.
- Connection must be local/loopback and the database must contain no user or payment data.
- Record PostgreSQL version, database name, host/socket, source commit, and checksums of the SQL inputs.
- Use only fabricated event IDs and UUIDs.
- If the environment cannot be proven disposable, stop without executing SQL.
- Do not use any connected Supabase credentials, production secrets, PayPal credentials, or service-role key from a hosted project.

## Test fixtures

Use a synthetic schema only. Create the minimum roles needed to test the intended privilege model (`anon`, `authenticated`, `service_role`) only inside the disposable PostgreSQL cluster. Create a synthetic `auth.users` table only if the companion block-table FK test requires it. Do not copy real Auth rows.

Apply only reviewed DDL in the disposable database. Do not apply the whole repository migration chain blindly: the historical branch migration and the current-main follow-up migrations must first be reconciled in a single ordered test fixture.

## Test matrix

| ID | Scenario | Expected result |
|---|---|---|
| PWH-01 | Initial table and columns | Table exists with expected fields, primary key and defaults. |
| PWH-02 | RLS | RLS is enabled on event table; no client policy exists. |
| PWH-03 | Client table privileges | `anon` and `authenticated` cannot SELECT, INSERT, UPDATE or DELETE event rows. |
| PWH-04 | RPC privileges | `anon`, `authenticated` and `public` cannot execute claim RPC; intended server role can. |
| PWH-05 | Function hardening | Inspect owner, SECURITY DEFINER, effective search path, fully qualified references, and default EXECUTE grants. Fail review if search-path safety is not demonstrated. |
| PWH-06 | Valid first claim | Valid event ID creates one row in `processing` and returns true. |
| PWH-07 | Duplicate processing claim | Second claim for same event while processing returns false and does not reset or duplicate the row. |
| PWH-08 | Processed/ignored event | Reclaim is denied; terminal state remains unchanged. |
| PWH-09 | Failed-event retry | A failed event can be reclaimed exactly as intended; state transition and audit timestamps are asserted. |
| PWH-10 | Invalid event ID | Null, empty, whitespace-only, and over-limit IDs are rejected consistently. |
| PWH-11 | Other input bounds | Null/overlong event type and resource ID behavior is explicit and bounded; reject unsafe inputs if the function contract requires it. |
| PWH-12 | Status constraint | Only the intended values are accepted, including `processing` after the extension; arbitrary statuses fail. |
| PWH-13 | Concurrent duplicate delivery | Two independent sessions claim the same event; exactly one returns true. |
| PWH-14 | Lease migration | `processing_started_at` exists; synthetic stale rows are handled by the intended recovery process; fresh rows are not reclaimed. |
| PWH-15 | Retry race | A failed/stale event cannot be processed concurrently by two sessions. |
| PWH-16 | Subscription block FK | Synthetic block row references a synthetic user; FK behavior on user deletion matches the documented `ON DELETE CASCADE` semantics. |
| PWH-17 | Retention and deletion | Event receipts have a documented retention policy; account deletion behavior is deliberate and does not erase required financial evidence. |
| PWH-18 | Repeatability | Re-running the fixture against a fresh disposable database produces the same schema and test outcomes. |

## Important design observations

1. The historical table DDL uses `event_id` as a primary key. A later migration adds a unique index on the same column; inspect the full migration history and the subsequent duplicate-index cleanup before applying any sequence. Avoid retaining redundant indexes.
2. The historical claim function uses `SECURITY DEFINER` with `search_path = public`. The test must verify the function owner and effective search path. Prefer a hardened empty search path with fully qualified object references if compatible; do not silently alter the source migration without a separately reviewed change.
3. The historical RPC permits a failed event to be claimed again, but the exact behavior for terminal and stale states must be covered by tests.
4. The processing lease migration includes a backfill UPDATE. In the harness it may run only against synthetic fixture rows.
5. The companion subscription-block table references `auth.users` with `ON DELETE CASCADE`. This is a separate deletion/retention decision and must not be conflated with webhook receipt retention.
6. A database role having a table grant is not the same as passing RLS. Test both privileges and policies; do not disable RLS.
7. Do not assert that a local synthetic harness proves the hosted Supabase TEST or production project has the same schema.

## Execution record template

### Focused probe execution record (not full PWH-01..PWH-18 coverage)

- PostgreSQL version: 16.16 (GitHub Actions ephemeral PostgreSQL service)
- Harness database: `sowia_privacy_harness` (ephemeral; no hosted Supabase connection)
- Local connection verified: not applicable; runner connected only to its job-local service container
- Source branch/commit: `feature/privacy-account-rights`, corrected fixture commit `2229b9fda1ce109760714ee30960a32cd07a88ae`
- SQL file: `tests/integration/paypal_webhook_historical_constraint_probe.sql`
- Test command: `psql --set ON_ERROR_STOP=1 --file tests/integration/paypal_webhook_historical_constraint_probe.sql`
- Tests passed: 1 complete fixture/lifecycle probe; 1 lease recovery probe; 20-way conditional claim concurrency test (exactly 1 winner, 19 rejected)
- Tests failed: 0 in the final corrected run (earlier harness iterations failed and were corrected; they are not counted as successful evidence)
- Tests skipped: all remaining scenarios PWH-01..PWH-18 not covered by this focused probe remain pending
- Evidence/log location: https://github.com/1826Sow/Sowia/actions/runs/47569803762 (conclusion: success; complete lifecycle, stale/fresh lease, and 20-way concurrent conditional claim checks). Earlier lifecycle-only run: https://github.com/1826Sow/Sowia/actions/runs/47569169492.
- Cleanup of disposable database confirmed: yes; GitHub Actions stopped and removed the PostgreSQL service container and job network after the run.

## Current result

- Test plan authored: yes.
- First probe: superseded; it omitted the later CHECK-constraint replacement in the same migration.
- Corrected probe: passed against an ephemeral PostgreSQL 16 database; reproduces the complete table/constraint/function sequence and checks first claim, duplicate in-progress delivery, failed retry, processed terminal state, RLS and client/server grants.
- Concurrent conditional claim test: 20 independent psql sessions targeted one synthetic event; exactly one returned the event row and 19 returned no row.
- Lease test: an event with an 11-minute-old processing timestamp was reclaimed once; a fresh lease was not reclaimed.
- PostgreSQL/Docker availability checked in the available execution container: yes; `psql`, `postgres`, `docker`, and `podman` are all unavailable.
- PostgreSQL tests executed: yes, focused complete-migration lifecycle, lease and 20-session concurrency probes; broader PWH-01..PWH-18 coverage remains pending.
- Supabase migrations executed: no.
- Supabase/Render/production changed: no.
- PayPal actions performed: no.
- Main branch or PR #181 changed: no.
- SOW IA PDF import or existing working features changed: no.

**Gate:** do not merge PR #181 or apply any PayPal migration based solely on this plan. First establish a disposable local PostgreSQL environment, run and review the test suite, reconcile the branch migration against current `main`, and separately verify the actual target project's schema through an authorized read-only review.
