"""Regression tests for the pre-login landing-page translation catalogue."""

from i18n import translate


def test_prelogin_landing_copy_is_translated_without_external_fallback():
    phrases = {
        "Votre espace personnel sécurisé.": "Your secure personal workspace.",
        "Explorez SOW IA : un espace numérique qui réunit assistance par intelligence artificielle, aide à la décision, outils documentaires et espaces dédiés aux projets et aux échanges.": "Explore SOW IA: a digital space bringing together AI assistance, decision support, document tools, and dedicated spaces for projects and collaboration.",
        "Découvrez notamment l’Assistant IA, les outils PDF et le Laboratoire PDF, SOWIA GLOBAL INTELLIGENCE, GLOBAL PORTFOLIO CONTROL, Night Exchange et Final Tech.": "Discover the AI Assistant, PDF tools and PDF Lab, SOW IA GLOBAL INTELLIGENCE, GLOBAL PORTFOLIO CONTROL, Night Exchange and Final Tech.",
        "Créez votre compte ou connectez-vous pour accéder à votre espace personnel sécurisé. Certaines fonctionnalités et certains services peuvent nécessiter un abonnement Premium.": "Create an account or sign in to access your secure personal workspace. Some features and services may require a Premium subscription.",
        "Connectez-vous avec l’adresse e-mail déjà associée à votre compte SOW IA : utilisez votre mot de passe ou demandez un lien sécurisé à usage unique. Aucun compte GitHub n’est nécessaire.": "Sign in with the email address already linked to your SOW IA account: use your password or request a secure one-time link. No GitHub account is required.",
    }
    for source, expected in phrases.items():
        assert translate(source, "English", allow_fallback=False) == expected


def test_prelogin_landing_copy_is_translated_in_all_supported_languages():
    phrases = (
        "Votre espace personnel sécurisé.",
        "Explorez SOW IA : un espace numérique qui réunit assistance par intelligence artificielle, aide à la décision, outils documentaires et espaces dédiés aux projets et aux échanges.",
        "Découvrez notamment l’Assistant IA, les outils PDF et le Laboratoire PDF, SOWIA GLOBAL INTELLIGENCE, GLOBAL PORTFOLIO CONTROL, Night Exchange et Final Tech.",
    )
    for language in ("English", "Español", "中文", "Deutsch", "العربية"):
        for phrase in phrases:
            assert translate(phrase, language, allow_fallback=False) != phrase


def test_french_prelogin_landing_copy_remains_unchanged():
    phrase = "Votre espace personnel sécurisé."
    assert translate(phrase, "Français", allow_fallback=False) == phrase
