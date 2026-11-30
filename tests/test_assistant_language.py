"""Tests that the assistant can converse beyond the interface languages."""
import pytest

from assistant import _offline_reply, build_system_prompt
from i18n import LANGUAGES


@pytest.mark.parametrize("language", LANGUAGES)
def test_interface_language_is_a_fallback_not_a_chat_restriction(language):
    prompt = build_system_prompt(language=language)

    assert "Detect the language of the user's latest message" in prompt
    assert "even when it is not one of the interface languages" in prompt
    assert "The interface language is only a fallback preference" in prompt


def test_assistant_supports_languages_outside_the_interface():
    prompt = build_system_prompt(language="Français")

    assert "Support any language you can understand" in prompt
    assert "do not restrict responses to the six interface languages" in prompt


def test_explicit_translation_request_overrides_the_default_language():
    prompt = build_system_prompt(language="English")

    assert "If the user explicitly asks for a different response language or a translation, follow that request" in prompt


def test_mixed_language_policy_uses_the_main_request_language():
    prompt = build_system_prompt(language="Deutsch")

    assert "For mixed-language messages, use the language of the main request" in prompt


@pytest.mark.parametrize(
    ("language", "expected_phrase"),
    [
        ("Français", "Le mode de secours de SOW IA"),
        ("English", "SOW IA is in fallback mode"),
        ("Español", "SOW IA está en modo de respaldo"),
        ("中文", "SOW IA 当前处于备用模式"),
        ("Deutsch", "SOW IA befindet sich im Ersatzmodus"),
        ("العربية", "يعمل SOW IA حاليًا في الوضع الاحتياطي"),
    ],
)
def test_offline_reply_still_uses_selected_interface_language(language, expected_phrase):
    assert _offline_reply([{"role": "user", "content": "Hello"}], language=language).startswith(expected_phrase)


def test_unknown_interface_language_uses_french_fallback_and_keeps_multilingual_support():
    prompt = build_system_prompt(language="Klingon")

    assert "Use French as the default response language" in prompt
    assert "Support any language you can understand" in prompt
    assert _offline_reply([], language="Klingon").startswith("Le mode de secours de SOW IA")
