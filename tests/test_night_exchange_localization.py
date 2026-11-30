from i18n import LANGUAGES, translate, _NIGHT_EXCHANGE_CATEGORY_TRANSLATIONS


NIGHT_EXCHANGE_COPY = (
    "Le marché mondial qui travaille pendant la nuit",
    "Inscrivez votre application, indiquez vos besoins et préparez des collaborations internationales.",
    "Chaque nouvelle fiche est privée et soumise à validation avant toute apparition dans l’annuaire public.",
)


def test_night_exchange_html_copy_is_translated_in_all_supported_languages():
    translated_languages = [language for language in LANGUAGES if language != "Français"]
    for language in translated_languages:
        for source in NIGHT_EXCHANGE_COPY:
            translated = translate(source, language)
            assert translated != source, (language, source)
            assert translated.strip(), (language, source)


def test_night_exchange_copy_keeps_french_source_language():
    for source in NIGHT_EXCHANGE_COPY:
        assert translate(source, "Français") == source


APP_MARKETPLACE_COPY = (
    "Découvrez les applications numériques partenaires validées dans l’écosystème SOW IA.",
    "Un catalogue international d’applications",
    "Explorez les solutions approuvées, comparez leurs domaines et repérez les services qui peuvent compléter vos projets. Seules les applications validées par SOW IA sont affichées.",
    "Filtrer par pays",
    "Domaine d’activité",
    "Tous les domaines",
    "Rechercher une application ou un service",
    "Catalogue en lecture seule : une fiche en attente ou refusée n’est jamais publiée ici. La consultation ne déclenche aucun contact, paiement ou partage de données.",
)


def test_app_marketplace_copy_is_translated_in_all_supported_languages():
    for language in LANGUAGES:
        if language == "Français":
            continue
        for source in APP_MARKETPLACE_COPY:
            translated = translate(source, language)
            assert translated != source, (language, source)
            assert translated.strip(), (language, source)


def test_app_marketplace_page_does_not_reference_night_exchange_tabs_out_of_scope():
    from pathlib import Path
    source = (Path(__file__).resolve().parents[1] / "app.py").read_text(encoding="utf-8")
    marketplace = source.split('elif page == "Bourse aux applications":', 1)[1].split(
        '\nelif page == "SOW IA Business Club":', 1
    )[0]
    assert "nex_tab_views" not in marketplace
    assert "nex_market_tab_index" not in marketplace


APP_MARKETPLACE_CATEGORIES = (
    "Productivité",
    "Commerce",
    "Finance",
    "Éducation",
    "Santé et bien-être",
    "Voyage",
    "Communication",
    "Création",
    "Services professionnels",
    "Logistique",
    "Culture et loisirs",
    "Autre",
)

def test_app_marketplace_categories_are_translated_in_all_supported_languages():
    for language in LANGUAGES:
        if language == "Français":
            continue
        for source in APP_MARKETPLACE_CATEGORIES:
            translated = translate(source, language)
            expected = _NIGHT_EXCHANGE_CATEGORY_TRANSLATIONS[language][source]
            assert translated == expected, (language, source, expected, translated)
            assert translated.strip(), (language, source)

