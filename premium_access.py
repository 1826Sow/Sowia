"""Persistent Premium entitlements backed by Supabase.

Reads use the authenticated user's RLS-scoped client. Writes require a
server-only service-role client and are called only after PayPal capture
validation succeeds.
"""
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation

from settings import get_setting


def create_admin_client():
    url = str(get_setting("SUPABASE_URL", "") or "").strip()
    service_key = str(get_setting("SUPABASE_SERVICE_ROLE_KEY", "") or "").strip()
    if not url or not service_key:
        return None
    if not url.startswith("https://"):
        raise ValueError("SUPABASE_URL doit utiliser HTTPS.")
    from supabase import create_client
    return create_client(url, service_key)


def get_entitlement(user_client, user):
    user_id = getattr(user, "id", None)
    if not user_id:
        raise PermissionError("Connexion requise.")
    print("[SOWIA_BOOT] stage:premium_entitlement:start", flush=True)
    try:
        result = (
            user_client.table("sowia_entitlements")
            .select("plan, status, provider, paypal_order_id, amount, currency, paypal_access_blocked, updated_at")
            .eq("user_id", str(user_id))
            .eq("plan", "premium")
            .eq("provider", "paypal")
            .eq("paypal_access_blocked", False)
            .maybe_single()
            .execute()
        )
    except Exception as exc:
        print(f"[SOWIA_BOOT] stage:premium_entitlement:error type={type(exc).__name__}", flush=True)
        raise
    print("[SOWIA_BOOT] stage:premium_entitlement:complete", flush=True)
    data = getattr(result, "data", None)
    return data if data and data.get("status") == "active" and data.get("paypal_access_blocked") is False else None


def grant_paypal_entitlement(admin_client, user_id, order_id, amount, currency):
    if admin_client is None:
        raise RuntimeError("Le stockage sécurisé des abonnements n'est pas configuré.")
    normalized_user_id = str(user_id or "").strip()
    normalized_order_id = str(order_id or "").strip()
    if not normalized_user_id or not normalized_order_id or amount is None:
        raise ValueError("Informations de paiement Premium incomplètes.")
    try:
        normalized_amount = Decimal(str(amount)).quantize(Decimal("0.01"))
    except (InvalidOperation, ValueError, TypeError):
        raise ValueError("Le montant Premium doit être un montant en euros valide.")
    if (
        not normalized_amount.is_finite()
        or normalized_amount <= 0
        or normalized_amount > Decimal("9999.99")
        or str(currency).upper() != "EUR"
    ):
        raise ValueError("Le montant Premium ou la devise ne sont pas valides.")
    payload = {
        "user_id": normalized_user_id,
        "plan": "premium",
        "status": "active",
        "provider": "paypal",
        "paypal_access_blocked": False,
        "paypal_order_id": normalized_order_id,
        "amount": f"{normalized_amount:.2f}",
        "currency": "EUR",
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }
    return (
        admin_client.table("sowia_entitlements")
        .upsert(payload, on_conflict="user_id")
        .execute()
        .data
    )


def require_workspace_access(workspace_id, user_client, user):
    """Require an active entitlement for the Professional workspace.

    The Personal workspace remains free. Professional access fails closed if
    the user is unauthenticated or the entitlement is missing/unreadable.
    """
    if str(workspace_id or "").strip().lower() != "professional":
        return None
    return require_active_entitlement(user_client, user)


def get_active_subscription(user_client, user):
    """Read an active recurring PayPal subscription through the user's RLS client."""
    user_id = getattr(user, "id", None)
    if not user_id:
        raise PermissionError("Connexion requise.")
    print("[SOWIA_BOOT] stage:premium_subscription:start", flush=True)
    try:
        result = (
            user_client.table("sowia_subscriptions")
            .select(
                "status, provider, paypal_subscription_id, paypal_plan_id, "
                "amount, currency, paypal_access_blocked, next_billing_time, updated_at"
            )
            .eq("user_id", str(user_id))
            .eq("paypal_access_blocked", False)
            .maybe_single()
            .execute()
        )
    except Exception as exc:
        print(f"[SOWIA_BOOT] stage:premium_subscription:error type={type(exc).__name__}", flush=True)
        raise
    print("[SOWIA_BOOT] stage:premium_subscription:complete", flush=True)
    data = getattr(result, "data", None)
    if not data or data.get("provider") != "paypal":
        return None
    status = str(data.get("status") or "").lower()
    if status == "active":
        return data
    # A cancelled subscription can still have a paid-through period.
    # Trust only the PayPal-reconciled next billing boundary stored by webhook.
    if status == "cancelled":
        try:
            paid_through = datetime.fromisoformat(
                str(data.get("next_billing_time") or "").replace("Z", "+00:00")
            )
        except (TypeError, ValueError):
            return None
        if paid_through.tzinfo is None:
            paid_through = paid_through.replace(tzinfo=timezone.utc)
        if paid_through > datetime.now(timezone.utc):
            return data
    return None



def get_active_paddle_subscription(user_client, user):
    """Read an active or trialing Paddle subscription through the user's RLS client."""
    user_id = getattr(user, "id", None)
    if not user_id:
        raise PermissionError("Connexion requise.")
    result = (
        user_client.table("sowia_paddle_subscriptions")
        .select(
            "status, paddle_subscription_id, paddle_customer_id, paddle_product_id, "
            "paddle_price_id, plan, billing_cycle, amount, currency, "
            "next_billed_at, current_period_ends_at, updated_at"
        )
        .eq("user_id", str(user_id))
        .in_("status", ["active", "trialing"])
        .order("updated_at", desc=True)
        .limit(1)
        .maybe_single()
        .execute()
    )
    data = getattr(result, "data", None)
    if not data:
        return None
    return data


def require_active_entitlement(user_client, user):
    """Allow Professional access for a valid one-time entitlement or active subscription.

    A missing or unreadable subscription table fails closed; it never grants access.
    Apply the subscription migration before relying on recurring plans.
    """
    entitlement = get_entitlement(user_client, user)
    if entitlement is not None:
        return entitlement
    try:
        subscription = get_active_subscription(user_client, user)
    except Exception:
        subscription = None
    if subscription is not None:
        return subscription
    try:
        paddle_subscription = get_active_paddle_subscription(user_client, user)
    except Exception:
        paddle_subscription = None
    if paddle_subscription is not None:
        return paddle_subscription
    raise PermissionError("Un accès SOW IA Premium actif est nécessaire.")
