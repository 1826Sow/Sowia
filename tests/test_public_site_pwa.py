"""Regression checks for the static SOW IA installable launcher."""
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1] / "public-site"


def test_public_launcher_declares_a_valid_installable_manifest():
    manifest = json.loads((ROOT / "manifest.webmanifest").read_text(encoding="utf-8"))
    assert manifest["name"] == "SOW IA"
    assert manifest["short_name"] == "SOW IA"
    assert manifest["start_url"] == "./"
    assert manifest["scope"] == "./"
    assert manifest["display"] == "standalone"
    assert manifest["icons"]
    assert (ROOT / "icon.svg").is_file()


def test_public_launcher_registers_its_scoped_service_worker():
    html = (ROOT / "index.html").read_text(encoding="utf-8")
    worker = (ROOT / "sw.js").read_text(encoding="utf-8")
    assert 'rel="manifest"' in html
    assert 'register("./sw.js", {scope: "./"})' in html
    assert 'const APP_SHELL' in worker
    assert '"./offline.html"' in worker
    assert (ROOT / "offline.html").is_file()


def test_launcher_does_not_claim_the_ai_app_is_available_offline():
    offline = (ROOT / "offline.html").read_text(encoding="utf-8").lower()
    assert "nécessitent une connexion internet" in offline
    worker = (ROOT / "sw.js").read_text(encoding="utf-8")
    assert "request.method !== \"GET\"" in worker
    assert "url.origin !== self.location.origin" in worker
