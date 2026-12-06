# SOW IA — Migration reconciliation (repository vs TEST)

Date: 2026-12-05

## Scope and safety

Read-only comparison of SQL migration files in the repository's `main` branch with the migration history reported by the dedicated Supabase project `SOWIA - TEST` (`mrbmoavotzcuzvnhfjla`).

No migration was applied. No schema, table, row, policy, trigger, secret, or production setting was changed. The production Supabase project was not queried in this step.

## Verified repository source files

The following financial migration files exist in `supabase/migrations/` on `main`:

- `20261110000100_sowia_financial_ledger.sql`
- `20261111000100_paypal_billing_ledger_link.sql`
- `20261116130000_align_paypal_financial_schema.sql`

Relevant source behavior:

- The first file creates `public.sowia_financial_transactions` if absent, adds `user_id` referencing `auth.users(id) ON DELETE CASCADE`, enables RLS, grants authenticated users SELECT only, and defines a PayPal refund-limit trigger.
- The second file adds nullable `paypal_subscription_id` and an index.
- The third file adds amount/currency columns to `sowia_entitlements` and ensures the subscription ID column exists on the financial table. It assumes the prerequisite tables already exist.

These are source-code definitions only; their presence in GitHub does not prove deployment.

## Supabase TEST migration history

A read-only `list_migrations` call returned the following early history:

- `20261116123012_harden_function_search_path_and_event_trigger_acl`
- `20261117111233_sowia_conversation_registry`
- `20261117113005_sowia_legacy_conversation_titles`

The returned TEST history also includes Night Exchange, memory, agent, and GLOBAL migrations through `20261129165740_sowia_global_collaboration_20261129`.

The three financial migration versions listed in the repository above do not appear in the returned TEST migration history. This agrees with the earlier read-only catalog inspection in TEST, which did not find `public.sowia_financial_transactions`.

## Reconciliation conclusion

1. The repository contains a financial-ledger migration chain that is not represented in the current TEST migration history.
2. The TEST schema therefore must not be assumed to contain the PayPal financial ledger or its refund trigger.
3. The `ON DELETE CASCADE` on the ledger's `user_id` in the source migration is not evidence that deletion is safe: other financial references, triggers, retention duties, and the actual deployed schema must be reconciled first.
4. The later alignment migration is dependent on earlier schema objects and must not be run alone.
5. The production project's migration history and schema remain unknown in this audit; no conclusion about production deployment is made.

## Next safe actions

- Keep account deletion implementation blocked pending an authoritative production schema/migration review.
- If a local PostgreSQL harness is available, build it from reviewed migration dependencies and synthetic data only. Do not copy production data or secrets.
- For any disposable test, reproduce FK/trigger behavior without disabling constraints or triggers.
- Resolve repository/TEST migration drift through a separately reviewed migration plan; do not apply missing migrations as part of this privacy audit.
- Before any future migration or deletion workflow, independently verify TEST and production schema states and document the intended target explicitly.

## Verification status

- Repository migration source files: inspected.
- Supabase TEST migration history: inspected read-only.
- Earlier TEST catalog absence of `sowia_financial_transactions`: retained as a separate read-only observation.
- Local PostgreSQL execution: not performed.
- Production inspection: not performed.
- DDL/DML, migration application, data deletion, deployment, merge, and PR: none.
