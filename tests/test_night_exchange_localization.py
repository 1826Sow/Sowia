from i18n import LANGUAGES, translate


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
