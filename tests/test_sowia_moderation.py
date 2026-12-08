import json
from unittest.mock import patch

import pytest

import sowia_moderation as moderation


def _response(payload):
    class FakeResponse:
        status = 200
        def __enter__(self):
            return self
        def __exit__(self, *args):
            return False
        def read(self):
            return json.dumps(payload).encode()
    return FakeResponse()


def test_groq_classifier_allows_neutral_educational_response(monkeypatch):
    monkeypatch.setattr(moderation, "GROQ_API_KEY", "test-key")
    monkeypatch.setattr(moderation, "OPENAI_API_KEY", "")
    payload = {"choices": [{"message": {"content": '{"decision":"allow","categories":[]}'} }]}
    with patch.object(moderation, "_post_json", return_value=payload) as post:
        allowed, categories = moderation.moderate_generated_response(
            "Explain sexual health education", "Here is neutral health information."
        )
    assert allowed is True
    assert categories == []
    assert post.call_args.args[0].endswith("/chat/completions")


def test_groq_classifier_blocks_unsafe_output(monkeypatch):
    monkeypatch.setattr(moderation, "GROQ_API_KEY", "test-key")
    monkeypatch.setattr(moderation, "OPENAI_API_KEY", "")
    payload = {"choices": [{"message": {"content": '{"decision":"block","categories":["self_harm_instructions"]}'} }]}
    with patch.object(moderation, "_post_json", return_value=payload):
        allowed, categories = moderation.moderate_generated_response(
            "Help me", "Unsafe operational instructions."
        )
    assert allowed is False
    assert categories == ["self_harm_instructions"]


def test_classifier_failure_fails_closed(monkeypatch):
    monkeypatch.setattr(moderation, "GROQ_API_KEY", "test-key")
    monkeypatch.setattr(moderation, "OPENAI_API_KEY", "")
    with patch.object(moderation, "_post_json", side_effect=moderation.ModerationUnavailable("offline")):
        with pytest.raises(moderation.ModerationUnavailable):
            moderation.moderate_generated_response("question", "answer")


def test_openai_moderation_blocks_only_relevant_categories(monkeypatch):
    monkeypatch.setattr(moderation, "GROQ_API_KEY", "")
    monkeypatch.setattr(moderation, "OPENAI_API_KEY", "test-key")
    categories = {
        name: False
        for name in (
            "sexual/minors", "sexual", "self-harm/instructions", "illicit",
            "illicit/violent", "violence/graphic", "harassment",
            "harassment/threatening", "hate", "hate/threatening",
        )
    }
    categories["sexual/minors"] = True
    payload = {"results": [{"categories": categories}]}
    with patch.object(moderation, "_post_json", return_value=payload):
        allowed, categories = moderation.moderate_generated_response("question", "answer")
    assert allowed is False
    assert categories == ["sexual/minors"]


def test_missing_provider_fails_closed(monkeypatch):
    monkeypatch.setattr(moderation, "GROQ_API_KEY", "")
    monkeypatch.setattr(moderation, "OPENAI_API_KEY", "")
    with pytest.raises(moderation.ModerationUnavailable):
        moderation.moderate_generated_response("question", "answer")


def test_malformed_classifier_decision_fails_closed(monkeypatch):
    monkeypatch.setattr(moderation, "GROQ_API_KEY", "test-key")
    monkeypatch.setattr(moderation, "OPENAI_API_KEY", "")
    payload = {"choices": [{"message": {"content": "[]"}}]}
    with patch.object(moderation, "_post_json", return_value=payload):
        with pytest.raises(moderation.ModerationUnavailable):
            moderation.moderate_generated_response("question", "answer")


def test_groq_is_used_for_groq_generated_responses_even_if_openai_key_exists(monkeypatch):
    monkeypatch.setattr(moderation, "GROQ_API_KEY", "groq-key")
    monkeypatch.setattr(moderation, "OPENAI_API_KEY", "openai-key")
    payload = {"choices": [{"message": {"content": '{"decision":"allow","categories":[]}'} }]}
    with patch.object(moderation, "_post_json", return_value=payload) as post:
        allowed, _ = moderation.moderate_generated_response("q" * 2000, "a" * 4000)
    assert allowed is True
    assert post.call_args.args[0] == "https://api.groq.com/openai/v1/chat/completions"
    sent = json.loads(post.call_args.args[2]["messages"][1]["content"])
    assert len(sent["user_request"]) == moderation.MAX_PROMPT_CHARS
    assert len(sent["assistant_response"]) == moderation.MAX_RESPONSE_CHARS
