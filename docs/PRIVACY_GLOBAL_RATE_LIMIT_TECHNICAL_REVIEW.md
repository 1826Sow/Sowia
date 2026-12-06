# GLOBAL rate-limit migration — technical review status

Date: 2026-12-06
Scope: isolated audit branch `feature/privacy-account-rights` and Supabase TEST metadata only.
No migration was applied. No production project was accessed or changed.

## Corrections made to the proposal

1. **Private schema creation is fail-closed.** The migration uses `CREATE SCHEMA sowia_private`, not `IF NOT EXISTS`, so it cannot silently reuse a pre-existing schema with unknown ownership or grants.
2. **No service-role helper grant.** A prior draft still granted EXECUTE on the private rate-limit helper to `service_role` despite its closing comment. That grant was removed. The public SECURITY DEFINER RPCs execute the helper as their owner.
3. **Bounded retention.** The unbounded DELETE was removed from each user request. A separate privileged purge function deletes at most 5,000 expired rows per call and uses `FOR UPDATE SKIP LOCKED`.
4. **Purge index.** Added a `created_at` index to support expiry cleanup.
5. **Lock-time timestamp.** The event timestamp is now captured only after the transaction-scoped advisory lock is acquired, avoiding a stale window timestamp after lock contention.
6. **Rollback procedure.** Added `docs/PRIVACY_GLOBAL_RATE_LIMIT_ROLLBACK.sql`, which restores the pre-change RPC definitions observed on TEST and drops the private schema. It intentionally discards rate-limit history and must only be used after confirming the migration was applied.

## Read-only environment findings

- Both existing public RPCs are owned by `postgres`, are SECURITY DEFINER, and have an empty search_path in TEST.
- The `pg_cron` extension is available at version 1.6.4 but is not installed (installed_version is null).
- `pgtap` is available but not installed.
- The proposed private schema does not currently exist in TEST.
- No DDL, DML, extension enablement, scheduling, or deployment was performed.

## Validation status

- Static source review: completed for the migration and rollback file.
- Live SQL syntax validation: not performed.
- Real transaction/concurrency test: not performed.
- RLS/ACL post-migration test: not performed.
- Purge schedule: not configured; pg_cron enablement would be a separate authorized change.
- Transaction isolation assumption: READ COMMITTED must be confirmed or explicitly tested before rollout.

## Release blockers

1. Run the migration on a disposable database with the exact TEST schema.
2. Run two-session concurrency tests for both action types and verify exact quota counts.
3. Verify effective privileges for anon, authenticated, service_role, and postgres after migration.
4. Verify rollback on the disposable database, including restored function definitions and grants.
5. Decide whether to enable pg_cron for scheduled purge or document a privileged manual purge process.
6. Approve the thresholds and user-facing rate-limit error mapping.
7. Only then request separate explicit authorization to apply the migration to Supabase TEST.

Production, `main`, Render, secrets, and live user data remain out of scope.

## Divergence warning: same migration path differs on main

The file `supabase/migrations/20261206000200_global_outbound_rate_limits.sql` also exists on `main`, but its contents are not equivalent to this audit-branch proposal. A read-only comparison on 2026-12-06 found these material differences:

- The `main` version captures `v_now` before acquiring the advisory transaction lock. Under contention, the timestamp can become stale while waiting; the audit-branch version captures it after the lock.
- The `main` version grants EXECUTE on the private helper to `service_role`; the audit-branch version revokes that privilege and relies on the owning SECURITY DEFINER RPCs.
- The `main` version does not include the bounded, privileged retention-purge function present in the audit-branch version.

Therefore, do not cherry-pick the missing `main` migration commit or merge the two migration files by path/name alone. Reconcile the SQL and repeat the disposable-database, ACL, concurrency, and rollback tests before any rollout. The audit-branch version remains unapplied.
