"""Unit tests for the isolated PayPal recurring-subscription helpers."""
import pytest

import paypal_subscriptions as paypal


def test_subscriptions_are_disabled_by_default(monkeypatch):
    monkeypatch.setattr(paypal, "_setting", lambda name, default="": default)
    assert paypal.paypal_subscription_configuration() is None


def test_enabled_but_incomplete_configuration_fails_closed(monkeypatch):
    values = {
        "SOWIA_SUBSCRIPTIONS_ENABLED": "true",
        "PAYPAL_CLIENT_ID": "client",
        "PAYPAL_CLIENT_SECRET": "secret",
        "PAYPAL_MODE": "sandbox",
        "PAYPAL_SUBSCRIPTION_RETURN_URL": "https://example.com/return",
        "PAYPAL_SUBSCRIPTION_CANCEL_URL": "https://example.com/cancel",
        # Missing plan ID must prevent checkout.
    }
    monkeypatch.setattr(paypal, "_setting", lambda name, default="": values.get(name, default))
    config = paypal.paypal_subscription_configuration()
    assert config is not None
    assert config["mode"] == "sandbox"
    assert config["plan_id"] == ""


def test_live_mode_requires_https_return_urls(monkeypatch):
    values = {
        "SOWIA_SUBSCRIPTIONS_ENABLED": "true",
        "PAYPAL_CLIENT_ID": "client",
        "PAYPAL_CLIENT_SECRET": "secret",
        "PAYPAL_PREMIUM_PLAN_ID": "P-123",
        "PAYPAL_MODE": "live",
        "PAYPAL_SUBSCRIPTION_RETURN_URL": "http://example.com/return",
        "PAYPAL_SUBSCRIPTION_CANCEL_URL": "https://example.com/cancel",
        "PAYPAL_SUBSCRIPTION_WEBHOOK_ID": "WH-123",
    }
    monkeypatch.setattr(paypal, "_setting", lambda name, default="": values.get(name, default))
    try:
        paypal.paypal_subscription_configuration()
    except ValueError as exc:
        assert "HTTPS" in str(exc)
    else:
        raise AssertionError("HTTP return URL should be rejected")


def test_subscription_id_validation_rejects_untrusted_input(monkeypatch):
    monkeypatch.setattr(paypal, "paypal_subscription_configuration", lambda: {
        "base_url": "https://api-m.sandbox.paypal.com",
        "client_id": "client",
        "client_secret": "secret",
    })
    monkeypatch.setattr(paypal, "_access_token", lambda config: "token")
    called = []
    monkeypatch.setattr(paypal.requests, "get", lambda *args, **kwargs: called.append(args))
    try:
        paypal.get_premium_subscription("../not-an-id")
    except ValueError as exc:
        assert "invalide" in str(exc)
    else:
        raise AssertionError("Invalid subscription ID should be rejected")
    assert called == []


def test_webhook_verification_requires_all_paypal_headers(monkeypatch):
    monkeypatch.setattr(paypal, "paypal_subscription_configuration", lambda: {
        "webhook_id": "WH-123",
        "base_url": "https://api-m.sandbox.paypal.com",
    })
    monkeypatch.setattr(paypal, "_access_token", lambda config: "token")
    called = []
    monkeypatch.setattr(paypal.requests, "post", lambda *args, **kwargs: called.append(args))
    assert paypal.verify_paypal_subscription_webhook(
        {"id": "EVENT-1"}, {"paypal-transmission-id": "only-one-header"}
    ) is False
    assert called == []


def test_checkout_configuration_does_not_require_webhook_id(monkeypatch):
    values = {
        "SOWIA_SUBSCRIPTIONS_ENABLED": "true",
        "PAYPAL_CLIENT_ID": "client",
        "PAYPAL_CLIENT_SECRET": "secret",
        "PAYPAL_PREMIUM_PLAN_ID": "P-123",
        "PAYPAL_MODE": "sandbox",
        "PAYPAL_SUBSCRIPTION_RETURN_URL": "https://example.com/return",
        "PAYPAL_SUBSCRIPTION_CANCEL_URL": "https://example.com/cancel",
    }
    monkeypatch.setattr(paypal, "_setting", lambda name, default="": values.get(name, default))
    config = paypal.paypal_subscription_configuration()
    assert config is not None
    assert config["webhook_id"] == ""


def test_live_paypal_mode_exposes_the_verified_subscription_flow():
    """Live uses the existing merchant plan and waits for webhook confirmation."""
    from pathlib import Path

    source = Path("app.py").read_text(encoding="utf-8")
    assert 'is_live_subscription = subscription_config["mode"] == "live"' in source
    assert 'S’abonner à SOW IA Premium · 9,90 €/mois' in source
    assert 'key="prepare_paypal_subscription"' in source
    assert "confirmation serveur par le webhook PayPal" in source


def test_live_plan_is_registered_from_existing_config_without_creating_a_plan(monkeypatch):
    class Query:
        def __init__(self):
            self.payload = None
        def upsert(self, payload, on_conflict=None):
            self.payload = payload
            return self
        def execute(self):
            return self
    class Admin:
        def __init__(self):
            self.query = Query()
        def table(self, name):
            assert name == "sowia_paypal_catalog"
            return self.query

    monkeypatch.setattr(paypal, "paypal_subscription_configuration", lambda: {
        "mode": "live", "plan_id": "P-LIVE123"
    })
    monkeypatch.setattr(paypal, "_setting", lambda name, default="": {
        "PAYPAL_PREMIUM_PRODUCT_ID": "PROD-LIVE123"
    }.get(name, default))
    admin = Admin()
    assert paypal.ensure_premium_plan(admin) == "P-LIVE123"
    assert admin.query.payload["mode"] == "live"
    assert admin.query.payload["paypal_product_id"] == "PROD-LIVE123"
    assert admin.query.payload["paypal_plan_id"] == "P-LIVE123"
    assert admin.query.payload["amount"] == "9.90"


def test_live_plan_requires_an_existing_configured_plan_id(monkeypatch):
    monkeypatch.setattr(paypal, "paypal_subscription_configuration", lambda: {
        "mode": "live",
        "base_url": "https://api-m.paypal.com",
        "client_id": "client",
        "client_secret": "secret",
        "plan_id": "",
    })
    try:
        paypal.ensure_premium_plan(object())
    except RuntimeError as exc:
        assert "PAYPAL_PREMIUM_PLAN_ID" in str(exc)
    else:
        raise AssertionError("Live checkout must require a pre-provisioned merchant plan")


def test_subscription_creation_requires_a_valid_plan_id(monkeypatch):
    monkeypatch.setattr(paypal, "paypal_subscription_configuration", lambda: {
        "base_url": "https://api-m.sandbox.paypal.com",
        "client_id": "client",
        "client_secret": "secret",
        "plan_id": "",
        "return_url": "https://example.com/return",
        "cancel_url": "https://example.com/cancel",
    })
    try:
        paypal.create_premium_subscription("00000000-0000-4000-8000-000000000001")
    except ValueError as exc:
        assert "forfait" in str(exc)
    else:
        raise AssertionError("Checkout must reject a missing plan ID")

@pytest.mark.parametrize("url,expected", [
    ("https://api-m.sandbox.paypal.com/v1/next?page=2", True),
    ("http://api-m.sandbox.paypal.com/v1/next", False),
    ("https://api-m.sandbox.paypal.com.evil.test/v1/next", False),
    ("https://api-m.sandbox.paypal.com:8443/v1/next", False),
    ("https://attacker@api-m.sandbox.paypal.com/v1/next", False),
    ("https://api-m.sandbox.paypal.com/v1/next#fragment", False),
])
def test_paypal_pagination_url_requires_exact_https_authority(url, expected):
    assert paypal._is_trusted_paypal_pagination_url(
        url, "https://api-m.sandbox.paypal.com"
    ) is expected



def test_sandbox_configuration_remains_available_when_public_toggle_is_off(monkeypatch):
    values = {
        "PAYPAL_CLIENT_ID": "sandbox-client",
        "PAYPAL_CLIENT_SECRET": "sandbox-secret",
        "PAYPAL_MODE": "sandbox",
        "PAYPAL_SUBSCRIPTION_RETURN_URL": "https://example.com/return",
        "PAYPAL_SUBSCRIPTION_CANCEL_URL": "https://example.com/cancel",
    }
    monkeypatch.setattr(paypal, "_subscriptions_enabled", lambda: False)
    monkeypatch.setattr(paypal, "_setting", lambda name, default="": values.get(name, default))

    config = paypal.paypal_subscription_configuration()

    assert config is not None
    assert config["mode"] == "sandbox"
    assert config["base_url"] == "https://api-m.sandbox.paypal.com"


def test_live_configuration_stays_blocked_when_public_toggle_is_off(monkeypatch):
    values = {
        "PAYPAL_CLIENT_ID": "live-client",
        "PAYPAL_CLIENT_SECRET": "live-secret",
        "PAYPAL_MODE": "live",
        "PAYPAL_SUBSCRIPTION_RETURN_URL": "https://example.com/return",
        "PAYPAL_SUBSCRIPTION_CANCEL_URL": "https://example.com/cancel",
    }
    monkeypatch.setattr(paypal, "_subscriptions_enabled", lambda: False)
    monkeypatch.setattr(paypal, "_setting", lambda name, default="": values.get(name, default))

    assert paypal.paypal_subscription_configuration() is None


def test_live_configuration_requires_explicit_public_toggle(monkeypatch):
    values = {
        "PAYPAL_CLIENT_ID": "live-client",
        "PAYPAL_CLIENT_SECRET": "live-secret",
        "PAYPAL_MODE": "live",
        "PAYPAL_SUBSCRIPTION_RETURN_URL": "https://example.com/return",
        "PAYPAL_SUBSCRIPTION_CANCEL_URL": "https://example.com/cancel",
    }
    monkeypatch.setattr(paypal, "_subscriptions_enabled", lambda: True)
    monkeypatch.setattr(paypal, "_setting", lambda name, default="": values.get(name, default))

    config = paypal.paypal_subscription_configuration()

    assert config is not None
    assert config["mode"] == "live"
    assert config["base_url"] == "https://api-m.paypal.com"



def test_browser_return_never_persists_subscription_entitlement(monkeypatch):
    class Query:
        def __init__(self, admin):
            self.admin = admin
        def select(self, fields):
            return self
        def eq(self, field, value):
            return self
        def maybe_single(self):
            return self
        def execute(self):
            return type("Result", (), {"data": {"paypal_plan_id": "P-EXPECTED"}})()
        def upsert(self, payload, on_conflict=None):
            self.admin.writes.append(payload)
            return self

    class Admin:
        def __init__(self):
            self.writes = []
        def table(self, name):
            assert name == "sowia_paypal_catalog"
            return Query(self)

    admin = Admin()
    monkeypatch.setattr(paypal, "paypal_subscription_configuration", lambda: {
        "mode": "live", "webhook_id": "WH-EXPECTED"
    })
    monkeypatch.setattr(paypal, "create_admin_client", lambda: admin, raising=False)
    monkeypatch.setattr("premium_access.create_admin_client", lambda: admin)
    monkeypatch.setattr(paypal, "get_premium_subscription", lambda subscription_id: {
        "id": subscription_id,
        "custom_id": "user-123",
        "plan_id": "P-EXPECTED",
        "status": "ACTIVE",
        "billing_info": {
            "last_payment": {
                "amount": {"currency_code": "EUR", "value": "9.90"},
                "time": "2026-12-06T10:00:00Z",
            },
            "next_billing_time": "2027-01-06T10:00:00Z",
        },
    })

    result = paypal.reconcile_returned_subscription(
        "I-ABCDEF12345", "user-123"
    )

    assert result["status"] == "awaiting_verified_webhook"
    assert result["user_id"] == "user-123"
    assert admin.writes == []


def test_live_plan_requires_existing_product_id_for_catalog_schema(monkeypatch):
    monkeypatch.setattr(paypal, "paypal_subscription_configuration", lambda: {
        "mode": "live", "plan_id": "P-LIVE123"
    })
    monkeypatch.setattr(paypal, "_setting", lambda name, default="": default)
    try:
        paypal.ensure_premium_plan(object())
    except RuntimeError as exc:
        assert "PAYPAL_PREMIUM_PRODUCT_ID" in str(exc)
    else:
        raise AssertionError("Live catalog must not write a NULL product ID")


def test_webhook_requires_completed_sale_and_exact_catalog_price():
    from pathlib import Path

    source = Path("supabase/functions/paypal-webhook/index.ts").read_text(encoding="utf-8")
    assert '"&select=paypal_plan_id,amount,currency&limit=1"' in source
    assert 'eventType === "PAYMENT.SALE.COMPLETED" && paymentAmountMatches' in source
    assert '(!hasExistingSubscription && !recoveryEvent && !cancellationStillPaid)' in source
    assert 'else if (paymentConfirmed && !accessBlocked)' in source
    assert 'eventType === "BILLING.SUBSCRIPTION.ACTIVATED"' not in source.split("const recoveryEvent", 1)[1].split(";", 1)[0]


def test_webhook_foundation_migration_creates_server_only_tables():
    from pathlib import Path

    migration = Path(
        "supabase/migrations/20261109000300_paypal_webhook_foundation.sql"
    ).read_text(encoding="utf-8")
    assert "create table if not exists public.sowia_paypal_webhook_events" in migration
    assert "create table if not exists public.sowia_paypal_subscription_blocks" in migration
    assert "processing_status in ('received', 'processing', 'processed', 'ignored', 'failed')" in migration
    assert "processing_started_at timestamptz" in migration
    assert "add column if not exists processing_started_at timestamptz" in migration
    assert "enable row level security" in migration
    assert "revoke all on public.sowia_paypal_webhook_events from public, anon, authenticated" in migration
    assert "revoke all on public.sowia_paypal_subscription_blocks from public, anon, authenticated" in migration
    assert "grant all on public.sowia_paypal_webhook_events to service_role" in migration
    assert "grant all on public.sowia_paypal_subscription_blocks to service_role" in migration
