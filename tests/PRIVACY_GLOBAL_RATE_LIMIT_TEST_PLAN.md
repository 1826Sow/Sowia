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
- Event rows older than 30 days are removed by a separate privileged, bounded-batch purge function; schedule/monitor that function operationally before rollout.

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
12. **Retention:** the privileged purge function deletes at most the requested batch (maximum 5,000) of events older than 30 days; recent events remain; repeated runs eventually clear the backlog.
13. **Search path:** helper and both protected RPCs retain an explicit empty search_path.
14. **Migration safety:** applying twice is not required to be idempotent for function replacement alone; validate migration ordering and rollback procedure in a disposable TEST clone before any real TEST application.

## Review blockers before rollout

- Confirm the migration runner/objects are owned by the intended privileged role (normally postgres).
- Confirm `sowia_private` does not already exist with unexpected ownership or grants.
- Confirm the deployed function definitions still match the preserved bodies in the draft migration.
- Confirm transaction isolation is READ COMMITTED for Supabase RPC requests; the advisory-lock + subsequent count relies on a fresh statement snapshot after waiting.
- Load-test advisory-lock contention and index performance; verify both actor/action/time and created_at indexes are used.
- Confirm the migration runner is the owner of the newly created private schema, table, and SECURITY DEFINER functions; the existing public RPCs are owned by postgres in TEST.
- Confirm the private purge function is invoked only by a trusted scheduler/operator; client roles and service_role receive no EXECUTE privilege.
- Confirm the project has an operational schedule and alerting for the bounded purge; without it, event rows accumulate.
- Product owner must approve the numeric thresholds and user-facing retry behavior.
- Add a stable client error mapping for SQLSTATE `P0001`; do not expose internal database details.
- Define a rollback migration that restores the exact pre-change RPC definitions and drops the private helper/table only after confirming no dependent objects.

## Important implementation note

The current draft records each allowed attempt before the business insert/update. Because both occur in one PostgreSQL transaction, an error in the later business operation rolls back the event insert as well. A concurrency test is mandatory: sequential happy-path tests alone do not validate the race condition.
