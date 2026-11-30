"""Regression tests for the complete six-language SOW IA Hub catalogue."""

from i18n import LANGUAGES, _HUB_SIX_LANGUAGE_TRANSLATIONS, translate


def test_hub_catalogue_covers_every_non_french_language():
    expected_languages = set(LANGUAGES) - {"Français"}
    assert set(_HUB_SIX_LANGUAGE_TRANSLATIONS) == expected_languages


def test_hub_catalogue_entries_are_returned_exactly():
    for language, entries in _HUB_SIX_LANGUAGE_TRANSLATIONS.items():
        for source, expected in entries.items():
            assert translate(source, language, allow_fallback=False) == expected


def test_french_remains_the_canonical_source_language():
    for entries in _HUB_SIX_LANGUAGE_TRANSLATIONS.values():
        for source in entries:
            assert translate(source, "Français", allow_fallback=False) == source
