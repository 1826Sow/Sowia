# GLOBAL outbound rate-limit regression test plan

Status: test specification for the un-applied migration proposal.
Target branch: `feature/privacy-account-rights`.
No test has been run against Supabase TEST and no database was changed.

## Policy under test

- `global_connect_request`: maximum 5 successful outbound requests in a rolling hour and 20 in 24 hours per actor.
- `global_project_invite`: maximum 10 successful outbound invitations in a rolling hour and 30 in 24 hours per actor.
- Quotas are independent by action and actor.
- Responses to existing requests/invitations are not throttled.
- Only successful protected RPC transactions should retain an event; a later exception rolls back the event with the transaction.
- Event rows older than 30 days are eligible for a separate privileged, bounded purge. The current migration does not invoke purge from guarded user RPCs; an operator must call the purge function or a separately approved scheduler must be configured.

## Required automated cases

1. **Below threshold:** five Connect actions in an hour succeed; the sixth is rejected. Ten project invitations in an hour succeed; the eleventh is rejected.
2. **Daily threshold:** with events distributed across more than one hour, the 21st Connect action within 24 hours is rejected; the 31st invitation is rejected.
3. **Window expiry:** an event older than one hour no longer contributes to hourly count; an event older than 24 hours no longer contributes to daily count.
4. **Actor isolation:** actor B can use their quota after actor A exhausts theirs.
5. **Action isolation:** exhausting Connect does not consume invitation quota and vice versa.
6. **Concurrency:** launch more simultaneous transactions than the hourly quota for one actor/action; exactly the configured number may commit, and all excess attempts must fail.
7. **Rollback semantics:** force a downstream business validation/constraint failure after the guard; verify that no rate event remains for that failed transaction.
8. **Authorization:** unauthenticated calls fail; non-owner/non-coordinator invitations fail before the quota event is retained.
9. **Business regression:** self-target rejection, unpublished/suspended profile rejection, message length checks, role whitelist, project membership checks, audit event insertion, and existing duplicate handling remain unchanged.
10. **Responses unaffected:** accept, decline, cancel, and other existing response paths remain callable after outbound quota exhaustion.
11. **Least privilege:** `anon`, `authenticated`, and `service_role` have no direct schema/table/function access to `sowia_private`; the existing SECURITY DEFINER RPC owner can invoke the private helper.
12. **Retention:** call `sowia_private.purge_global_outbound_rate_events(batch_size)` as the owning privileged database role; verify no more than `batch_size` rows are deleted, expired rows are removed over repeated batches, and recent rows remain. Verify that `anon`, `authenticated`, and `service_role` cannot execute the purge function.
13. **Search path:** helper and both protected RPCs retain an explicit empty search_path.
14. **Migration safety:** applying twice is not required to be idempotent for function replacement alone; validate migration ordering and rollback procedure in a disposable TEST clone before any real TEST application.

## Review blockers before rollout

- Confirm the migration runner/objects are owned by the intended privileged role (normally postgres).
- Confirm `sowia_private` does not already exist with unexpected ownership or grants.
- Confirm the deployed function definitions still match the preserved bodies in the draft migration.
- Confirm transaction isolation is READ COMMITTED for Supabase RPC requests; the advisory-lock + subsequent count relies on a fresh statement snapshot after waiting.
- Load-test advisory-lock contention and index performance.
- Product owner must approve the numeric thresholds and user-facing retry behavior.
- Add a stable client error mapping for SQLSTATE `P0001`; do not expose internal database details.
- Define and rehearse a rollback migration that restores the pre-change RPC behavior and existing grants, then drops the private helper/table only after confirming no dependent objects.
- Define a privileged operational owner for retention purge. The current migration creates no cron job and grants no purge execution to application roles.
- Define the client-facing rate-limit response contract. The current SQL raises SQLSTATE `P0001` with a generic HINT; it does not calculate an exact retry-after time.

## Important implementation note

The current draft records each allowed attempt before the business insert/update. Because both occur in one PostgreSQL transaction, an error in the later business operation rolls back the event insert as well. A concurrency test is mandatory: sequential happy-path tests alone do not validate the race condition.


## Environment-specific blockers observed during review (2026-12-06)

- Supabase TEST reports pg_cron 1.6.4 as available, but its installed version is null (not enabled). No schedule was created. Enabling pg_cron and scheduling the purge require a separately reviewed database change.
- pgtap is available but not installed in TEST. No database test suite was run.
- The Supabase tool session did not provide an isolated disposable database or two independent sessions for a real concurrency test. Do not claim concurrency verification from static inspection.
- The migration draft now fails closed if `sowia_private` already exists, grants no direct helper execution to service_role, uses a separate bounded purge function, and records the event timestamp only after acquiring the advisory lock.
- Confirm transaction isolation is READ COMMITTED or test the lock/count algorithm under the actual transaction isolation used by PostgREST before rollout.


## Additional static review findings (2026-12-06)

- Live TEST metadata confirms both existing RPCs are owned by `postgres`, are `SECURITY DEFINER`, and have `search_path` empty. Existing EXECUTE grants are `authenticated=true`, `service_role=true`, `anon=false`; the migration uses `CREATE OR REPLACE`, so existing ACLs are retained.
- Live TEST reports `READ COMMITTED`, matching the required snapshot behavior for the advisory-lock/count sequence.
- `sowia_private` does not exist and `pg_cron` is not installed in TEST. No schema or extension was created.
- The rollback definitions are behaviorally equivalent to the currently observed pre-migration RPC bodies; they normalize built-in calls to `pg_catalog`. Rehearse on a disposable clone before relying on rollback.
- No SQL compilation, execution, or multi-session concurrency test has been performed. Static review is not a substitute for these tests.
