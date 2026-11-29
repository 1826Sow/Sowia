"""Scheduled, read-only-first prospect discovery for SOW IA.

The worker discovers public business leads and stores them in the existing
owner-scoped sowia_growth_leads table. It NEVER sends email, submits forms,
purchases services, or represents a lead as a verified customer.

Required runtime environment:
  SUPABASE_URL
  SUPABASE_SERVICE_ROLE_KEY (Render secret; never commit or print)
  SOWIA_OWNER_USER_ID (UUID of the account that owns the CRM records)

Optional:
  SOWIA_MARKETS="France,United Kingdom,United States,Canada,Germany"
  SOWIA_MAX_RESULTS_PER_QUERY=5
"""
from __future__ import annotations

import logging
import os
import re
from urllib.parse import urlparse

from ddgs import DDGS
from supabase import create_client

LOGGER = logging.getLogger("sowia_growth_worker")
logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"))

OFFERS = (
    "AI platform, intelligent automation, AI assistants for businesses",
    "AI document analysis, PDF workflow automation, business productivity",
    "custom AI agents, digital transformation, enterprise AI solutions",
)
SIGNALS = (
    ("Prospects entreprises", "company business digital transformation artificial intelligence"),
    ("Partenariats", "technology partnership AI software integration partner"),
    ("Programmes et appels d'offres", "AI innovation grant procurement tender digital"),
)


def _required_env(name: str) -> str:
    value = os.getenv(name, "").strip()
    if not value:
        raise RuntimeError(f"Configuration manquante: {name}")
    return value


def _safe_url(value: object) -> str:
    url = str(value or "").strip()
    parsed = urlparse(url)
    return url[:1000] if parsed.scheme in {"http", "https"} and parsed.netloc else ""


def _organization(title: str, url: str) -> str:
    cleaned = re.sub(r"\s+", " ", str(title or "").strip())
    if cleaned and cleaned.lower() not in {"home", "homepage", "website"}:
        return cleaned[:180]
    host = urlparse(url).netloc.lower().removeprefix("www.")
    return host[:180] or "Organisation à identifier"


def build_queries(markets: list[str]) -> list[tuple[str, str, str]]:
    queries = []
    for market in markets:
        market = market.strip()
        if not market:
            continue
        for signal_name, signal_terms in SIGNALS:
            for offer in OFFERS:
                queries.append((market, signal_name, f'"{market}" {signal_terms} {offer}'))
    return queries


def collect_public_leads(markets: list[str], max_results: int = 5) -> list[dict]:
    """Collect and deduplicate candidate leads; all remain unverified."""
    if not 1 <= max_results <= 10:
        raise ValueError("SOWIA_MAX_RESULTS_PER_QUERY doit être compris entre 1 et 10.")
    found: dict[str, dict] = {}
    with DDGS(timeout=15) as search:
        for market, category, query in build_queries(markets):
            try:
                results = search.text(query, region="wt-wt", safesearch="moderate",
                                      max_results=max_results, backend="auto")
            except Exception as exc:
                LOGGER.warning("Recherche ignorée (%s): %s", market, type(exc).__name__)
                continue
            for result in results or []:
                if not isinstance(result, dict):
                    continue
                url = _safe_url(result.get("href") or result.get("url"))
                if not url:
                    continue
                title = str(result.get("title") or "").strip()
                summary = str(result.get("body") or result.get("content") or "").strip()
                key = url.casefold()
                if key in found:
                    continue
                found[key] = {
                    "organization": _organization(title, url),
                    "country": market[:100],
                    "region": "",
                    "partner_type": category,
                    "website": url,
                    "source_url": url,
                    "notes": ("Piste publique non vérifiée. " + summary)[:2000],
                    "status": "À vérifier",
                }
    return list(found.values())


def persist_new_leads(client, owner_id: str, leads: list[dict]) -> int:
    """Insert only unseen URLs for this owner; never overwrite existing CRM rows."""
    table = client.table("sowia_growth_leads")
    existing = table.select("source_url").eq("user_id", owner_id).execute()
    seen = {
        str(row.get("source_url") or "").strip().casefold()
        for row in (getattr(existing, "data", None) or [])
    }
    fresh = []
    for lead in leads:
        url = str(lead.get("source_url") or "").strip()
        if not url or url.casefold() in seen:
            continue
        fresh.append({"user_id": owner_id, "workspace_id": "personal", **lead})
        seen.add(url.casefold())
    if fresh:
        table.insert(fresh).execute()
    return len(fresh)


def main() -> int:
    url = _required_env("SUPABASE_URL")
    key = _required_env("SUPABASE_SERVICE_ROLE_KEY")
    owner_id = _required_env("SOWIA_OWNER_USER_ID")
    markets = [
        item.strip() for item in os.getenv(
            "SOWIA_MARKETS",
            "France,United Kingdom,United States,Canada,Germany"
        ).split(",") if item.strip()
    ]
    max_results = int(os.getenv("SOWIA_MAX_RESULTS_PER_QUERY", "5"))
    client = create_client(url, key)
    leads = collect_public_leads(markets, max_results=max_results)
    inserted = persist_new_leads(client, owner_id, leads)
    LOGGER.info("Prospection terminée: %d pistes examinées, %d nouvelles pistes enregistrées.",
                len(leads), inserted)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
