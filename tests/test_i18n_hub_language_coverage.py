from i18n import translate


HUB_COPY = [
    "Un point d’entrée unique pour vos outils personnels, vos activités professionnelles et les services réservés à l’administration.",
    "Retrouvez vos conversations, reprenez vos travaux, accédez à vos documents et gardez vos projets au même endroit. Les données restent isolées entre vos espaces Personnel et Professionnel.",
    "Opportunités & revenus",
    "Paramètres & accessibilité",
    "À tester",
    "Validé",
    "Connecté",
    "Non attribué",
    "Échanges récents",
    "Projets récents",
]


def test_hub_dashboard_copy_is_translated_in_all_supported_languages():
    for language in ("English", "Español", "中文", "Deutsch", "العربية"):
        for phrase in HUB_COPY:
            assert translate(phrase, language, allow_fallback=False) != phrase, (
                language,
                phrase,
            )


def test_french_remains_the_canonical_source_language():
    for phrase in HUB_COPY:
        assert translate(phrase, "Français", allow_fallback=False) == phrase
