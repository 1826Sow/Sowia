"""Regression tests for uncatalogued pre-authentication translations."""

from unittest.mock import patch

import pytest

from pre_auth_i18n import translate_pre_auth


@pytest.mark.parametrize("language", ["English", "Español", "中文", "Deutsch", "العربية"])
def test_uncatalogued_pre_auth_copy_uses_translation_fallback(language):
    source = "Texte inédit affiché sur la page de connexion."
    with patch(
        "pre_auth_i18n._translate",
        side_effect=lambda text, selected_language, allow_fallback: (
            "Translated login text" if allow_fallback else text
        ),
    ) as fallback:
        assert translate_pre_auth(source, language) == "Translated login text"
    assert fallback.call_args_list == [
        ((source, language), {"allow_fallback": False}),
        ((source, language), {"allow_fallback": True}),
    ]


def test_french_pre_auth_copy_does_not_call_translation_service():
    source = "Texte français de connexion."
    with patch("pre_auth_i18n._translate") as fallback:
        assert translate_pre_auth(source, "Français") == source
    fallback.assert_not_called()


def test_known_english_pre_auth_copy_keeps_curated_translation():
    source = "Votre espace de travail personnel sécurisé."
    with patch("pre_auth_i18n._translate", side_effect=lambda text, language, allow_fallback: text) as fallback:
        assert translate_pre_auth(source, "English") == "Your secure personal workspace."
    fallback.assert_called_once_with(source, "English", allow_fallback=False)
