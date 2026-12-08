"""Tests for safe assistant-provider error handling."""
import httpx
import pytest
import openai

import assistant


@pytest.mark.parametrize(
    ("error", "message"),
    [
        (
            openai.APIConnectionError(
                message="private network detail",
                request=httpx.Request("POST", "https://api.example.test"),
            ),
            "ne parvient pas à joindre",
        ),
        (
            openai.APITimeoutError(
                request=httpx.Request("POST", "https://api.example.test"),
            ),
            "trop de temps",
        ),
        (
            openai.APIStatusError(
                message="private provider detail",
                response=httpx.Response(
                    503,
                    request=httpx.Request("POST", "https://api.example.test"),
                ),
                body=None,
            ),
            "problème temporaire",
        ),
    ],
)
def test_answer_translates_provider_errors_without_leaking_details(
    monkeypatch, error, message
):
    monkeypatch.setattr(assistant, "GROQ_API_KEY", "test-key")

    class FakeCompletions:
        def create(self, **kwargs):
            raise error

    class FakeClient:
        def __init__(self, **kwargs):
            self.chat = type("Chat", (), {"completions": FakeCompletions()})()

    monkeypatch.setattr(assistant, "OpenAI", FakeClient)

    with pytest.raises(RuntimeError, match=message) as raised:
        assistant.answer([{"role": "user", "content": "Bonjour"}])

    assert "private" not in str(raised.value)


def test_answer_reports_missing_api_key_without_calling_provider(monkeypatch):
    monkeypatch.setattr(assistant, "GROQ_API_KEY", "")

    def unexpected_client(**kwargs):
        pytest.fail("The provider must not be called without an API key.")

    monkeypatch.setattr(assistant, "OpenAI", unexpected_client)

    with pytest.raises(RuntimeError, match="Aucune clé GROQ_API_KEY"):
        assistant.answer([{"role": "user", "content": "Bonjour"}])



def test_groq_rate_limit_never_falls_back_to_paid_openai_generation(monkeypatch):
    monkeypatch.setattr(assistant, "GROQ_API_KEY", "groq-key")
    monkeypatch.setattr(assistant, "OPENAI_API_KEY", "openai-key")
    monkeypatch.setattr(assistant, "GROQ_MODEL", "openai/gpt-oss-20b")
    calls = []

    class FakeCompletions:
        def create(self, **kwargs):
            calls.append(kwargs["model"])
            request = httpx.Request("POST", "https://api.groq.com")
            response = httpx.Response(429, request=request)
            raise openai.RateLimitError("throttled", response=response, body=None)

    class FakeClient:
        def __init__(self, api_key, base_url=None):
            assert api_key == "groq-key"
            assert base_url == "https://api.groq.com/openai/v1"
            self.chat = type("Chat", (), {"completions": FakeCompletions()})()

    monkeypatch.setattr(assistant, "OpenAI", FakeClient)
    result = assistant.answer([{"role": "user", "content": "Bonjour"}])

    assert "mode de secours" in result
    assert calls == ["openai/gpt-oss-20b"]


def test_openai_key_alone_is_never_used_for_chat_generation(monkeypatch):
    monkeypatch.setattr(assistant, "GROQ_API_KEY", "")
    monkeypatch.setattr(assistant, "OPENAI_API_KEY", "openai-key")

    def unexpected_client(**kwargs):
        pytest.fail("OpenAI must never be used for paid chat generation.")

    monkeypatch.setattr(assistant, "OpenAI", unexpected_client)
    with pytest.raises(RuntimeError, match="GROQ_API_KEY"):
        assistant.answer([{"role": "user", "content": "Bonjour"}])
