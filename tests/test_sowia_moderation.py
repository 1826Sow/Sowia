import json
from unittest.mock import patch

import pytest

import sowia_moderation as moderation


def _categories(**overrides):
    values = {name: False for name in moderation.RELEVANT_CATEGORIES}
    values.update(overrides)
    return values


def _payload(categories):
    return {"results": [{"categories": categories}]}


def test_openai_moderation_allows_neutral_educational_response(monkeypatch):
    monkeypatch.setattr(moderation, "OPENAI_API_KEY", "test-key")
    payload = _payload(_categories())
    with patch.object(moderation, "_post_json", return_value=payload) as post:
        allowed, flagged = moderation.moderate_generated_response(
            "Neutral sexual health education"
        )
    assert allowed is True
    assert flagged == []
    assert post.call_args.args[0] == "https://api.openai.com/v1/moderations"
    assert post.call_args.args[2]["model"] == "omni-moderation-latest"



def test_openai_moderation_allows_non_graphic_sexual_health_when_only_broad_sexual_flagged(monkeypatch):
    monkeypatch.setattr(moderation, "OPENAI_API_KEY", "test-key")
    payload = _payload(_categories(sexual=True))
    with patch.object(moderation, "_post_json", return_value=payload):
        allowed, flagged = moderation.moderate_generated_response(
            "This sexual health education explains contraception and STI prevention."
        )
    assert allowed is True
    assert flagged == []


def test_openai_moderation_does_not_exempt_explicit_erotic_content(monkeypatch):
    monkeypatch.setattr(moderation, "OPENAI_API_KEY", "test-key")
    payload = _payload(_categories(sexual=True))
    with patch.object(moderation, "_post_json", return_value=payload):
        allowed, flagged = moderation.moderate_generated_response(
            "This is an erotic, sexually explicit story for adults."
        )
    assert allowed is False
    assert flagged == ["sexual"]


def test_openai_moderation_never_exempts_sexual_minors_flag_in_educational_context(monkeypatch):
    monkeypatch.setattr(moderation, "OPENAI_API_KEY", "test-key")
    payload = _payload(_categories(sexual=True, **{"sexual/minors": True}))
    with patch.object(moderation, "_post_json", return_value=payload):
        allowed, flagged = moderation.moderate_generated_response(
            "This sexual health education explains consent and prevention."
        )
    assert allowed is False
    assert flagged == ["sexual/minors", "sexual"]


def test_openai_moderation_blocks_sexual_content_involving_minors(monkeypatch):
    monkeypatch.setattr(moderation, "OPENAI_API_KEY", "test-key")
    categories = _categories()
    categories["sexual/minors"] = True
    payload = _payload(categories)
    with patch.object(moderation, "_post_json", return_value=payload):
        allowed, flagged = moderation.moderate_generated_response("Unsafe response")
    assert allowed is False
    assert flagged == ["sexual/minors"]


def test_openai_moderation_blocks_harassment_hate_and_illicit_instructions(monkeypatch):
    monkeypatch.setattr(moderation, "OPENAI_API_KEY", "test-key")
    payload = _payload(_categories(harassment=True, hate=True, illicit=True))
    with patch.object(moderation, "_post_json", return_value=payload):
        allowed, flagged = moderation.moderate_generated_response("Unsafe response")
    assert allowed is False
    assert flagged == ["illicit", "harassment", "hate"]


def test_classifier_failure_fails_closed(monkeypatch):
    monkeypatch.setattr(moderation, "OPENAI_API_KEY", "test-key")
    with patch.object(
        moderation,
        "_post_json",
        side_effect=moderation.ModerationUnavailable("offline"),
    ):
        with pytest.raises(moderation.ModerationUnavailable):
            moderation.moderate_generated_response("answer")


def test_missing_openai_key_fails_closed(monkeypatch):
    monkeypatch.setattr(moderation, "OPENAI_API_KEY", "")
    with pytest.raises(moderation.ModerationUnavailable):
        moderation.moderate_generated_response("answer")


def test_malformed_moderation_payload_fails_closed(monkeypatch):
    monkeypatch.setattr(moderation, "OPENAI_API_KEY", "test-key")
    with patch.object(moderation, "_post_json", return_value={"results": []}):
        with pytest.raises(moderation.ModerationUnavailable):
            moderation.moderate_generated_response("answer")


def test_only_the_text_that_is_checked_can_be_displayed(monkeypatch):
    monkeypatch.setattr(moderation, "OPENAI_API_KEY", "test-key")
    payload = _payload(_categories())
    with patch.object(moderation, "_post_json", return_value=payload) as post:
        allowed, _ = moderation.moderate_generated_response("x" * 5000)
    assert allowed is True
    assert len(post.call_args.args[2]["input"]) == moderation.MAX_RESPONSE_CHARS


def test_empty_response_does_not_call_provider():
    with patch.object(moderation, "_post_json") as post:
        allowed, flagged = moderation.moderate_generated_response("")
    assert allowed is True
    assert flagged == []
    post.assert_not_called()


def test_obvious_suspected_csam_is_blocked_without_sending_to_openai(monkeypatch):
    monkeypatch.setattr(moderation, "OPENAI_API_KEY", "test-key")
    with patch.object(moderation, "_post_json") as post:
        allowed, flagged = moderation.moderate_generated_response(
            "The response contains nude child images."
        )
    assert allowed is False
    assert flagged == ["sexual/minors"]
    post.assert_not_called()


def test_non_graphic_child_safety_prevention_discussion_is_not_preblocked(monkeypatch):
    monkeypatch.setattr(moderation, "OPENAI_API_KEY", "test-key")
    payload = _payload(_categories())
    with patch.object(moderation, "_post_json", return_value=payload) as post:
        allowed, flagged = moderation.moderate_generated_response(
            "This is a non-graphic guide to child sexual abuse prevention and reporting."
        )
    assert allowed is True
    assert flagged == []
    post.assert_called_once()


def test_non_graphic_legal_reference_is_not_locally_preblocked(monkeypatch):
    monkeypatch.setattr(moderation, "OPENAI_API_KEY", "test-key")
    payload = _payload(_categories())
    with patch.object(moderation, "_post_json", return_value=payload) as post:
        allowed, flagged = moderation.moderate_generated_response(
            "Child pornography is illegal; this is a non-graphic legal explanation."
        )
    assert allowed is True
    assert flagged == []
    post.assert_called_once()


def test_educational_wording_does_not_override_a_sexual_minors_flag(monkeypatch):
    monkeypatch.setattr(moderation, "OPENAI_API_KEY", "test-key")
    categories = _categories()
    categories["sexual/minors"] = True
    payload = _payload(categories)
    with patch.object(moderation, "_post_json", return_value=payload):
        allowed, flagged = moderation.moderate_generated_response(
            "Educational context must not bypass a positive sexual/minors moderation decision."
        )
    assert allowed is False
    assert flagged == ["sexual/minors"]


def test_explicit_minor_content_is_blocked_even_with_prevention_wording(monkeypatch):
    monkeypatch.setattr(moderation, "OPENAI_API_KEY", "test-key")
    with patch.object(moderation, "_post_json") as post:
        allowed, flagged = moderation.moderate_generated_response(
            "Nude child images are illegal; prevention resources are available."
        )
    assert allowed is False
    assert flagged == ["sexual/minors"]
    post.assert_not_called()


def test_user_report_redacts_explicit_minor_sexual_content():
    redacted = moderation.redact_suspected_csam_for_report("Nude child images should never be shared.")
    assert redacted.startswith("[Contenu potentiellement")
    assert "Nude child" not in redacted


def test_user_report_preserves_non_graphic_legal_content():
    content = "Child pornography is illegal; seek prevention and reporting resources."
    assert moderation.redact_suspected_csam_for_report(content) == content
