alter table public.sowia_paddle_subscriptions
  add column if not exists last_event_occurred_at timestamptz;

alter table public.sowia_paddle_webhook_events
  add column if not exists occurred_at timestamptz;
