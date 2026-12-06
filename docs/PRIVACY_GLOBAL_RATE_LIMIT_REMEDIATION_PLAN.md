# GLOBAL anti-abuse rate limiting — remediation plan

Status: design proposal only; not deployed and not applied to any database.
Scope: SOWIA GLOBAL Connect requests and GLOBAL Project invitations.
Target: isolated audit branch `feature/privacy-account-rights` only.

## Evidence from the current application branch

Reviewed `cloud_storage.py`:
- `create_global_connection_request()` validates the signed-in user, validates the message through `sowia_global_connect.validate_connection_message()`, validates the public ID shape, then calls `sowia_global_connect_request`.
- `invite_global_project_member()` validates the signed-in user and invitation role, then calls `sowia_global_project_invite`.
- Neither call path contains a per-user/per-target rate limiter or cooldown.
- The validation modules `sowia_global_connect.py` and `sowia_global_collaboration.py` validate payloads and projections; they do not implement rate limiting.
- Existing row uniqueness / pending-request checks prevent certain duplicate records but do not constrain repeated attempts across different targets.

This establishes that rate limiting is not visible in these inspected paths. It does not prove that no upstream gateway or platform-wide control exists.

## Security design

Implement enforcement inside PostgreSQL RPC transactions, not only in the Python/UI layer. The database is the trust boundary because clients can call RPCs directly.

1. Add a private rate-limit event table in a non-exposed schema (prefer a dedicated schema with no USAGE for `anon` or `authenticated`).
2. Record only the minimum required identifiers: actor UUID, action key, target UUID where applicable, and server-generated timestamp. Do not store message bodies, public profile details, IP addresses, or device fingerprints.
3. Enforce limits atomically in the same transaction as the protected RPC using a transaction-scoped advisory lock or an equivalent concurrency-safe mechanism. A check-then-insert sequence without serialization is insufficient.
4. Call the guard at the beginning of both `sowia_global_connect_request` and `sowia_global_project_invite`, before inserting or changing business records.
5. Keep all existing ownership, recipient resolution, role, Premium, RLS, and audit checks intact. Rate limiting is an additional gate, not a replacement.
6. Do not apply a limit to accept/decline/cancel responses; a legitimate recipient must be able to manage an existing request even when outbound creation is throttled.
7. Use server time only. Return a stable, non-sensitive error code and a retry-after interval; do not reveal another user's activity.
8. Add retention/purge for rate-limit events, with a short documented retention period. Ensure cleanup cannot race with active checks.
9. Make limits configurable by action and window, but do not allow clients to supply or override them.

## Initial thresholds for product review (not yet approved)

These are conservative starting values for load testing, not active policy:
- GLOBAL Connect: 5 new requests per actor per hour and 20 per actor per rolling 24 hours.
- GLOBAL Projects: 10 new invitations per actor per hour and 30 per actor per rolling 24 hours.
- Optional per-target guard: 2 new invitations/requests to the same target in 24 hours, only if product rules confirm legitimate retries are not required.

A clear cooldown response should include the earliest retry time. Thresholds should be reviewed against normal usage before release.

## Required tests before any TEST database migration

- A single actor below the threshold succeeds.
- The next action above each threshold is rejected.
- Rolling-window boundary behavior is correct.
- Parallel requests cannot exceed the threshold (concurrency test).
- Two different actors have independent quotas.
- Different targets still count toward the actor-wide quota.
- Target-specific quota, if enabled, is isolated by actor and target.
- Failed validation or unauthorized attempts do not create misleading business rows.
- Existing accepted/declined/cancelled response flows remain available.
- Existing RLS, Premium gating, recipient/ownership checks, and idempotency behavior remain unchanged.
- The rate-limit store is inaccessible to `anon` and `authenticated`; only guarded server-side functions can mutate it.
- Cleanup and retention tests pass.

## Rollout controls

- No migration has been applied.
- No production project has been queried or modified for this proposal.
- Do not apply this design until the exact thresholds, schema, RPC integration, tests, and rollback plan have been reviewed.
- Any SQL mutation requires separate explicit authorization for Supabase TEST. Production remains out of scope.
