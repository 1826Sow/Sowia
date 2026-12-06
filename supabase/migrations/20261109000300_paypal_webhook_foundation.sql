-- Server-only persistence required by the PayPal webhook Edge Function.
-- This migration intentionally creates only the two missing webhook tables.
-- It does not touch entitlements, subscriptions, existing payments, or secrets.

create table if not exists public.sowia_paypal_webhook_events (
    event_id text primary key,
    event_type text not null,
    resource_id text,
    received_at timestamptz not null default now(),
    processed_at timestamptz,
    processing_status text not null default 'received'
        check (processing_status in ('received', 'processing', 'processed', 'ignored', 'failed')),
    processing_started_at timestamptz
);

-- Also repairs an earlier partial installation without replacing existing rows.
alter table public.sowia_paypal_webhook_events
    add column if not exists processing_started_at timestamptz;

alter table public.sowia_paypal_webhook_events enable row level security;
revoke all on public.sowia_paypal_webhook_events from public, anon, authenticated;
grant all on public.sowia_paypal_webhook_events to service_role;

-- A refund/reversal can arrive before an activation event. Keep the block
-- independent of the subscription row so it cannot be lost during ordering.
create table if not exists public.sowia_paypal_subscription_blocks (
    paypal_subscription_id text primary key,
    user_id uuid not null references auth.users(id) on delete cascade,
    source_event_id text not null,
    blocked_at timestamptz not null default now()
);

alter table public.sowia_paypal_subscription_blocks enable row level security;
revoke all on public.sowia_paypal_subscription_blocks from public, anon, authenticated;
grant all on public.sowia_paypal_subscription_blocks to service_role;
