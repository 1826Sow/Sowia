"""Tests that assistant replies follow the selected interface language."""
import pytest

from assistant import _offline_reply, build_system_prompt


@pytest.mark.parametrize(
    ("language", "required_instruction"),
    [
        ("Français", "Réponds toujours en français."),
        ("English", "Always respond in English."),
        ("Español", "Responde siempre en español."),
        ("中文", "始终使用简体中文回答。"),
        ("Deutsch", "Antworte immer auf Deutsch."),
        ("العربية", "أجب دائمًا باللغة العربية الفصحى."),
    ],
)
def test_system_prompt_enforces_selected_response_language(language, required_instruction):
    prompt = build_system_prompt(language=language)

    assert required_instruction in prompt
    assert "RESPONSE LANGUAGE — MANDATORY" in prompt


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
def test_offline_reply_uses_selected_language(language, expected_phrase):
    reply = _offline_reply([{"role": "user", "content": "Hello"}], language=language)

    assert reply.startswith(expected_phrase)


def test_unknown_language_uses_french_as_safe_default():
    reply = _offline_reply([], language="unsupported")

    assert reply.startswith("Le mode de secours de SOW IA")



@pytest.mark.parametrize(
    "message_language",
    [
        "日本語",
        "Português",
        "हिन्दी",
        "Русский",
        "Türkçe",
        "Kiswahili",
        "한국어",
        "Italiano",
        "فارسی",
        "বাংলা",
    ],
)
def test_system_prompt_supports_languages_beyond_interface_choices(message_language):
    prompt = build_system_prompt(language="Français")

    assert "reply in that same language" in prompt
    assert "even when it is not one of the interface languages" in prompt
    assert "do not limit responses to a fixed language list" in prompt
    assert "INTERFACE LANGUAGE FALLBACK" in prompt


def test_explicit_requested_output_language_overrides_message_language():
    prompt = build_system_prompt(language="Deutsch")

    assert "If the user explicitly requests an answer or translation in a different language" in prompt
    assert "follow that request for the requested content" in prompt


def test_interface_language_is_a_fallback_not_a_forced_reply_language():
    prompt = build_system_prompt(language="English")

    assert "The interface language is only a fallback" in prompt
    assert "Determine the language of the user's latest" in prompt
