"""Regression tests for post-login dashboard localization."""

from i18n import translate


def test_dashboard_labels_are_translated_in_english():
    phrases = {
        "Votre compte et vos espaces de travail": "Your account and workspaces",
        "Projets récents": "Recent projects",
        "Échanges récents": "Recent exchanges",
        "Actions rapides": "Quick Actions",
        "Mes discussions & projets": "My discussions & projects",
        "Espace Personnel": "Personal Workspace",
        "Espace Professionnel": "Professional Workspace",
        "Opportunités & revenus": "Opportunities & revenue",
        "Paramètres & accessibilité": "Settings & accessibility",
        "Tous les outils SOW IA": "All SOW IA tools",
        "Vos espaces SOW IA": "Your SOW IA spaces",
    }
    for source, expected in phrases.items():
        assert translate(source, "English", allow_fallback=False) == expected


def test_dashboard_labels_have_translations_for_all_supported_languages():
    phrases = (
        "Votre compte et vos espaces de travail",
        "Projets récents",
        "Échanges récents",
        "Actions rapides",
        "Mes discussions & projets",
        "Espace Personnel",
        "Espace Professionnel",
        "Opportunités & revenus",
        "Paramètres & accessibilité",
        "Tous les outils SOW IA",
        "Vos espaces SOW IA",
    )
    for language in ("English", "Español", "中文", "Deutsch", "العربية"):
        for phrase in phrases:
            assert translate(phrase, language, allow_fallback=False) != phrase


def test_french_dashboard_labels_remain_unchanged():
    for phrase in ("Projets récents", "Mes discussions & projets", "Espace Professionnel"):
        assert translate(phrase, "Français", allow_fallback=False) == phrase
