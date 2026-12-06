-- SOW IA account-closure preflight: READ ONLY catalog inspection.
-- Run ONLY in the dedicated SOW IA - TEST project, never production.
-- This script performs SELECT statements against PostgreSQL catalogs only.
-- It does not create temporary objects, change data, disable triggers, or alter RLS.

-- 1) Confirm presence and RLS state of relevant tables.
select
    n.nspname as schema_name,
    c.relname as table_name,
    c.relrowsecurity as rls_enabled,
    c.relforcerowsecurity as rls_forced
from pg_class c
join pg_namespace n on n.oid = c.relnamespace
where n.nspname = 'public'
  and c.relkind in ('r', 'p')
  and (
      c.relname in (
          'sowia_financial_transactions',
          'sowia_nex_ledger',
          'sowia_nex_revenue_ledger',
          'sowia_nex_trades',
          'sowia_nex_share_classes',
          'sowia_global_audits',
          'sowia_messages',
          'sowia_memory_items',
          'sowia_projects'
      )
      or c.relname like 'sowia\_nex\_%' escape '\'
  )
order by c.relname;

-- 2) Foreign keys touching Auth users or the financial/market tables.
-- The definitions expose ON DELETE behavior (CASCADE / RESTRICT / SET NULL).
select
    con.conname as constraint_name,
    src_ns.nspname as source_schema,
    src.relname as source_table,
    dst_ns.nspname as target_schema,
    dst.relname as target_table,
    pg_get_constraintdef(con.oid, true) as definition
from pg_constraint con
join pg_class src on src.oid = con.conrelid
join pg_namespace src_ns on src_ns.oid = src.relnamespace
join pg_class dst on dst.oid = con.confrelid
join pg_namespace dst_ns on dst_ns.oid = dst.relnamespace
where con.contype = 'f'
  and (
      (dst_ns.nspname = 'auth' and dst.relname = 'users')
      or src.relname like 'sowia\_nex\_%' escape '\'
      or dst.relname like 'sowia\_nex\_%' escape '\'
      or src.relname = 'sowia_financial_transactions'
      or dst.relname = 'sowia_financial_transactions'
  )
order by source_schema, source_table, constraint_name;

-- 3) User-defined triggers on immutable/financial tables.
-- Trigger definitions are inspected, never disabled or invoked by this query.
select
    n.nspname as schema_name,
    c.relname as table_name,
    t.tgname as trigger_name,
    pg_get_triggerdef(t.oid, true) as trigger_definition,
    p.proname as function_name,
    pg_get_functiondef(p.oid) as function_definition
from pg_trigger t
join pg_class c on c.oid = t.tgrelid
join pg_namespace n on n.oid = c.relnamespace
join pg_proc p on p.oid = t.tgfoid
where not t.tgisinternal
  and n.nspname = 'public'
  and (
      c.relname in (
          'sowia_financial_transactions',
          'sowia_nex_ledger',
          'sowia_nex_revenue_ledger',
          'sowia_nex_trades'
      )
      or c.relname like 'sowia\_nex\_%' escape '\'
  )
order by c.relname, t.tgname;

-- 4) RLS policies on the same tables.
select
    schemaname,
    tablename,
    policyname,
    permissive,
    roles,
    cmd,
    qual,
    with_check
from pg_policies
where schemaname = 'public'
  and (
      tablename in (
          'sowia_financial_transactions',
          'sowia_nex_ledger',
          'sowia_nex_revenue_ledger',
          'sowia_nex_trades',
          'sowia_nex_share_classes',
          'sowia_messages',
          'sowia_memory_items',
          'sowia_projects'
      )
      or tablename like 'sowia\_nex\_%' escape '\'
  )
order by tablename, policyname;

-- 5) Effective table privileges for client roles on the inspected tables.
select
    table_schema,
    table_name,
    grantee,
    privilege_type
from information_schema.role_table_grants
where table_schema = 'public'
  and grantee in ('anon', 'authenticated')
  and (
      table_name in (
          'sowia_financial_transactions',
          'sowia_nex_ledger',
          'sowia_nex_revenue_ledger',
          'sowia_nex_trades',
          'sowia_nex_share_classes'
      )
      or table_name like 'sowia\_nex\_%' escape '\'
  )
order by table_name, grantee, privilege_type;

-- End of read-only preflight. Review results before designing destructive flows.
