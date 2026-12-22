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



def test_launcher_exposes_install_guidance_for_mobile_and_desktop():
    html = (ROOT / "index.html").read_text(encoding="utf-8")
    assert 'id="install"' in html
    assert "beforeinstallprompt" in html
    assert "apple-mobile-web-app-capable" in html
    for platform_label in ("Android", "iPhone / iPad", "Windows · macOS · Linux"):
        assert platform_label in html
    assert "Ajouter à l’écran d’accueil" in html
    assert "Ouvrir le lanceur installable" in html


def test_multiplatform_installation_guide_is_present_and_transparent():
    guide = (ROOT.parent / "docs" / "INSTALLER_SOWIA_MULTIPLATEFORME.md").read_text(encoding="utf-8")
    assert "Windows, macOS et Linux" in guide
    assert "iPhone et iPad" in guide
    assert "pas un installateur natif" in guide
    assert "nécessitent une connexion Internet" in guide
