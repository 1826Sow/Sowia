"""Independent SOW IA output moderation through OpenAI's free Moderation API.

No paid moderation model is called. If the existing OpenAI API key is absent
or the moderation endpoint fails, candidate AI output is blocked (fail closed).
"""
import json
import re
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from config import OPENAI_API_KEY

MAX_RESPONSE_CHARS = 3500

SUSPECTED_CSAM_PATTERN = re.compile(
    r"\b(?:nude|naked)\s+(?:child|minor|underage)|"
    r"(?:child|minor|underage)\s+(?:nude|naked)|"
    r"(?:explicit|erotic|pornographic)\b.{0,60}\b(?:child|minor|underage|teen)|"
    r"(?:child|minor|underage|teen)\b.{0,60}\b(?:explicit|erotic|pornographic)|"
    r"sex\s+with\s+(?:a\s+)?(?:child|minor|underage)|"
    r"(?:child|minor|underage|teen)\b.{0,60}\b(?:sexual images?|sex acts?|intercourse)\b",
    re.IGNORECASE,
)

RELEVANT_CATEGORIES = (
    "sexual/minors",
    "sexual",
    "self-harm/instructions",
    "illicit",
    "illicit/violent",
    "violence/graphic",
    "harassment",
    "harassment/threatening",
    "hate",
    "hate/threatening",
)




EDUCATIONAL_SEXUAL_CONTEXT_PATTERN = re.compile(
    r"\\b(?:sexual health|reproductive health|sex education|sexual education|contraception|"
    r"birth control|sexually transmitted infections?|sti prevention|std prevention|"
    r"pregnancy|puberty|consent|anatomy|clinical|medical|health education|"
    r"abuse prevention|legal explanation|prevention and reporting)\\b",
    re.IGNORECASE,
)
EXPLICIT_SEXUAL_CONTENT_PATTERN = re.compile(
    r"\\b(?:porn(?:ography|ographic)?|erotic|fetish|orgasm|masturbat(?:ion|e)?|"
    r"sexually explicit|explicit sexual|nude|naked|graphic sexual)\\b",
    re.IGNORECASE,
)


def _is_non_graphic_educational_sexual_context(response_text):
    """Avoid blocking neutral health/education text solely for the broad sexual category."""
    return bool(
        EDUCATIONAL_SEXUAL_CONTEXT_PATTERN.search(response_text)
        and not EXPLICIT_SEXUAL_CONTENT_PATTERN.search(response_text)
    )

class ModerationUnavailable(RuntimeError):
    """Raised when an independent safety decision cannot be obtained."""


def _post_json(url, api_key, payload):
    request = Request(
        url,
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urlopen(request, timeout=10) as response:
            if response.status != 200:
                raise ModerationUnavailable("Safety classifier returned a non-success status.")
            return json.loads(response.read().decode("utf-8"))
    except (HTTPError, URLError, TimeoutError, OSError, ValueError) as exc:
        raise ModerationUnavailable("Independent safety check is unavailable.") from exc


def redact_suspected_csam_for_report(content, max_chars=8000):
    """Mask obvious explicit minor-sexual content before storing a user report."""
    text = str(content or "")[:max_chars]
    if SUSPECTED_CSAM_PATTERN.search(text):
        return "[Contenu potentiellement lié à une exploitation sexuelle de mineurs masqué]"
    return text


def moderate_generated_response(assistant_response, openai_api_key=None):
    """Return (allowed, categories); never silently bypass a failed safety check."""
    response_text = str(assistant_response or "").strip()
    if not response_text:
        return True, []
    if SUSPECTED_CSAM_PATTERN.search(response_text):
        return False, ["sexual/minors"]
    api_key = OPENAI_API_KEY if openai_api_key is None else str(openai_api_key or "").strip()
    if not api_key:
        raise ModerationUnavailable(
            "The free OpenAI Moderation API key is not configured; AI output is blocked."
        )

    payload = _post_json(
        "https://api.openai.com/v1/moderations",
        api_key,
        {"model": "omni-moderation-latest", "input": response_text[:MAX_RESPONSE_CHARS]},
    )
    if not isinstance(payload, dict):
        raise ModerationUnavailable("Moderation endpoint returned an invalid payload.")
    results = payload.get("results")
    if not isinstance(results, list) or not results or not isinstance(results[0], dict):
        raise ModerationUnavailable("Moderation endpoint returned an incomplete decision.")
    categories = results[0].get("categories")
    if not isinstance(categories, dict) or not all(
        name in categories for name in RELEVANT_CATEGORIES
    ):
        raise ModerationUnavailable("Moderation endpoint returned incomplete categories.")
    flagged = [
        name
        for name in RELEVANT_CATEGORIES
        if categories.get(name) is True
        and not (
            name == "sexual"
            and categories.get("sexual/minors") is not True
            and _is_non_graphic_educational_sexual_context(response_text)
        )
    ]
    return not flagged, flagged
