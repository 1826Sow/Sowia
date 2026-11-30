"""Regression tests for the curated six-language pre-authentication interface."""

from unittest.mock import patch

import pytest

from pre_auth_i18n import _CURRENT, translate_pre_auth


LANGUAGES = ["English", "Español", "中文", "Deutsch", "العربية"]

CURRENT_UI_STRINGS = [
    "Votre espace personnel sécurisé.",
    "PLATEFORME INTELLIGENTE · VISION INTERNATIONALE",
    "Explorez SOW IA : un espace numérique qui réunit assistance par intelligence artificielle, aide à la décision, outils documentaires et espaces dédiés aux projets et aux échanges.",
    "Découvrez notamment l’Assistant IA, les outils PDF et le Laboratoire PDF, SOWIA GLOBAL INTELLIGENCE, GLOBAL PORTFOLIO CONTROL, Night Exchange et Final Tech.",
    "Créez votre compte ou connectez-vous pour accéder à votre espace personnel sécurisé. Certaines fonctionnalités et certains services peuvent nécessiter un abonnement Premium.",
    "ASSISTANT IA",
    "Un espace de dialogue et d’aide à la réflexion.",
    "OUTILS DOCUMENTAIRES",
    "Import, lecture et conversion de documents PDF et d’images.",
    "VISION INTERNATIONALE",
    "Des espaces dédiés à l’intelligence globale, aux projets et aux échanges.",
    "Connexion à SOW IA",
    "Connectez-vous avec l’adresse e-mail déjà associée à votre compte SOW IA : utilisez votre mot de passe ou demandez un lien sécurisé à usage unique. Aucun compte GitHub n’est nécessaire.",
    "Connexion à mon compte SOW IA",
    "Créer un compte SOW IA — nouveau compte uniquement",
    "Créer un compte SOW IA",
    "Créez votre compte avec votre adresse e-mail. Vous recevrez un message de confirmation avant de vous connecter.",
    "Votre adresse e-mail",
    "Mot de passe (8 caractères minimum)",
    "Confirmer le mot de passe",
    "Créer mon compte",
    "Connexion avec mot de passe",
    "Après avoir confirmé votre adresse e-mail, vous pourrez vous connecter directement avec votre mot de passe, sans attendre un nouveau lien e-mail.",
    "Adresse e-mail",
    "Mot de passe",
    "VALIDER",
    "Connexion par e-mail",
    "Saisissez l'adresse e-mail déjà associée à votre compte SOW IA, puis validez. Un lien sécurisé à usage unique sera envoyé ; aucun nouveau compte ne sera créé.",
    "Adresse e-mail du compte SOW IA",
    "Valider",
    "Diagnostic de retour : ",
    "aucun retour de connexion reçu",
    "Adresse de retour sécurisée : ",
]


@pytest.mark.parametrize("language", LANGUAGES)
def test_current_pre_auth_copy_is_curated_for_every_language(language):
    missing = [source for source in CURRENT_UI_STRINGS if source.replace("SOWIA", "SOW IA") not in _CURRENT[language]]
    assert not missing, f"{language} is missing translations: {missing}"
    for source in CURRENT_UI_STRINGS:
        translated = translate_pre_auth(source, language)
        assert translated != source, f"{language} left French text untranslated: {source}"
        assert "SOWIA" not in translated
        assert "SOW IA" in translated or source not in {"ASSISTANT IA", "OUTILS DOCUMENTAIRES", "VISION INTERNATIONALE", "VALIDER", "Adresse e-mail", "Mot de passe"}


@pytest.mark.parametrize("language", LANGUAGES)
def test_uncatalogued_pre_auth_copy_is_preserved_without_machine_translation(language):
    source = "Texte inédit affiché sur la page de connexion."
    with patch("pre_auth_i18n._translate", side_effect=AssertionError("unexpected translation fallback")) as fallback:
        assert translate_pre_auth(source, language) == source
    fallback.assert_not_called()


def test_french_pre_auth_copy_does_not_call_translation_service():
    source = "Texte français de connexion."
    with patch("pre_auth_i18n._translate") as fallback:
        assert translate_pre_auth(source, "Français") == source
    fallback.assert_not_called()


def test_legacy_english_pre_auth_copy_keeps_curated_translation():
    source = "Votre espace de travail personnel sécurisé."
    with patch("pre_auth_i18n._translate", side_effect=lambda text, language, allow_fallback: text) as fallback:
        assert translate_pre_auth(source, "English") == "Your secure personal workspace."
    fallback.assert_called_once_with(source, "English", allow_fallback=False)
