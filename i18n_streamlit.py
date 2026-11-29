"""Apply SOW IA interface translations to all Streamlit display surfaces.

The wrapper changes presentation text only. It never changes option values,
session-state keys, route identifiers, uploaded files or user-authored data.
"""
from functools import wraps
import re

_LOCALIZABLE_STREAMLIT_CALLS = (
    "title", "header", "subheader", "caption",
    "info", "success", "warning", "error", "exception",
    "button", "form_submit_button", "download_button", "link_button",
    "text_input", "text_area", "selectbox", "radio", "checkbox",
    "toggle", "file_uploader", "date_input", "time_input",
    "number_input", "slider", "select_slider", "multiselect",
    "expander", "metric", "markdown", "text", "tabs", "status", "chat_input",
    "spinner", "progress", "write",
)


def get_streamlit_language(session_state):
    """Return the active UI language for both pre-auth and authenticated screens."""
    if session_state.get("sowia_authenticated_user_id"):
        return session_state.get("sowia_language") or "Français"
    return (
        session_state.get("sowia_pre_auth_language")
        or session_state.get("sowia_language")
        or "Français"
    )


def _translate_catalogue_only(value, language, translate):
    """Translate only exact catalogue entries; fail closed for unknown translators."""
    try:
        return translate(value, language, allow_fallback=False)
    except TypeError:
        # A translator without strict catalogue mode cannot safely distinguish
        # interface labels from user-authored text, so preserve the original.
        return value


def _translate_markdown_phrase(value, language, translate, *, allow_fallback=False):
    """Translate a short UI heading; ordinary Markdown text stays catalogue-only."""
    try:
        return translate(value, language, allow_fallback=allow_fallback)
    except TypeError:
        # Keep compatibility with simple injected translators used by tests.
        return translate(value, language)


def _translate_html_headings(value, language, translate):
    """Translate visible HTML title nodes, including titles with nested inline tags."""
    from html import escape, unescape

    patterns = (
        re.compile(r"(?P<opening><h[1-6]\b[^>]*>)(?P<inner>.*?)(?P<closing></h[1-6]\s*>)", re.IGNORECASE),
        re.compile(
            r"(?P<opening><div\b[^>]*class=['\"][^'\"]*(?:title|heading|kicker)[^'\"]*['\"][^>]*>)"
            r"(?P<inner>.*?)(?P<closing></div\s*>)",
            re.IGNORECASE,
        ),
        re.compile(
            r"(?P<opening><span\b[^>]*class=['\"][^'\"]*(?:title|heading|kicker)[^'\"]*['\"][^>]*>)"
            r"(?P<inner>.*?)(?P<closing></span\s*>)",
            re.IGNORECASE,
        ),
    )

    def replace_heading(match):
        inner = match.group("inner")
        # Translate the visible phrase even when designers wrap it in inline tags.
        # Keep the outer title element and its CSS classes unchanged.
        visible = unescape(re.sub(r"<[^>]*>", "", inner)).strip()
        if not visible or len(visible) > 180:
            return match.group(0)
        translated = _translate_markdown_phrase(
            visible, language, translate, allow_fallback=True
        )
        return match.group("opening") + escape(translated, quote=False) + match.group("closing")

    for pattern in patterns:
        value = pattern.sub(replace_heading, value)
    return value


def _translate_html_text_nodes(value, language, translate):
    """Translate only exact catalogue matches in visible HTML text nodes.

    Tags, attributes, CSS, URLs and unknown/user-authored text are preserved.
    """
    from html import escape, unescape

    parts = re.split(r"(<[^>]*>)", value)
    output = []
    for part in parts:
        if not part or part.startswith("<"):
            output.append(part)
            continue
        decoded = unescape(part)
        stripped = decoded.strip()
        if not stripped:
            output.append(part)
            continue
        translated = _translate_catalogue_only(stripped, language, translate)
        if translated == stripped:
            output.append(part)
            continue
        leading = decoded[: len(decoded) - len(decoded.lstrip())]
        trailing = decoded[len(decoded.rstrip()):]
        output.append(leading + escape(translated, quote=False) + trailing)
    return "".join(output)


def _translate_markdown_text(value, language, translate):
    """Translate exact UI phrases line by line while preserving Markdown."""
    output = []
    in_code_fence = False
    for line in value.splitlines(keepends=True):
        stripped = line.strip()
        if stripped.startswith(chr(96) * 3) or stripped.startswith("~~~"):
            in_code_fence = not in_code_fence
            output.append(line)
            continue
        if in_code_fence or not stripped or "](" in line or "![" in line:
            output.append(line)
            continue

        # HTML-based cards and hero sections often contain the visible page titles.
        # Translate only explicit heading/title/kicker elements, never paragraph copy,
        # CSS, attributes, URLs or user-authored content.
        if "<" in line and ">" in line:
            localized_html = _translate_html_headings(line, language, translate)
            localized_html = _translate_html_text_nodes(localized_html, language, translate)
            output.append(localized_html)
            continue

        ending = "\n" if line.endswith("\n") else ""
        body = line[:-1] if ending else line
        patterns = (
            r"^(\s*#{1,6}\s+)(.+)$",
            r"^(\s*\*\*)(.+?)(\*\*\s*)$",
            r"^(\s*(?:[-*+]\s+|\d+\.\s+))(.+)$",
            r"^(\s*>\s*)(.+)$",
        )
        translated_line = body
        for pattern_index, pattern in enumerate(patterns):
            match = re.match(pattern, body)
            if match:
                # A Markdown heading is unambiguously interface chrome. Allow the
                # cached short-label fallback for missing catalogue entries; keep
                # list items and quoted/user text restricted to curated translations.
                allow_fallback = pattern_index == 0
                if len(match.groups()) == 2:
                    prefix, phrase = match.groups()
                    translated_line = prefix + _translate_markdown_phrase(
                        phrase, language, translate, allow_fallback=allow_fallback
                    )
                else:
                    prefix, phrase, suffix = match.groups()
                    translated_line = prefix + _translate_markdown_phrase(
                        phrase, language, translate, allow_fallback=allow_fallback
                    ) + suffix
                break
        else:
            if not any(token in body for token in ("**", chr(96), "{", "}")):
                translated_line = _translate_markdown_phrase(body, language, translate)
        output.append(translated_line + ending)
    return "".join(output)


def install_streamlit_localization(st_module, translate, get_language):
    """Localize UI labels while leaving arbitrary st.write content untouched."""

    def wrap_method(target, method_name, bound):
        original = getattr(target, method_name, None)
        if original is None or getattr(original, "_sowia_localized", False):
            return

        @wraps(original)
        def localized(*args, __original=original, __method=method_name, __bound=bound, **kwargs):
            language = get_language() or "Français"
            label_index = 1 if __bound else 0
            mutable_args = list(args)

            if __method == "write":
                # st.write may display user-authored text. Translate only exact
                # curated UI labels; never apply automatic fallback translation
                # to project names, conversations, files or free-form content.
                mutable_args = [
                    _translate_catalogue_only(value, language, translate)
                    if isinstance(value, str) else value
                    for value in mutable_args
                ]
            elif len(mutable_args) > label_index and isinstance(mutable_args[label_index], str):
                first = mutable_args[label_index]
                if __method == "markdown":
                    first = _translate_markdown_text(first, language, translate)
                else:
                    first = translate(first, language)
                mutable_args[label_index] = first
            elif isinstance(kwargs.get("label"), str):
                kwargs["label"] = translate(kwargs["label"], language)

            tabs_index = 1 if __bound else 0
            if __method == "tabs" and len(mutable_args) > tabs_index and isinstance(mutable_args[tabs_index], (list, tuple)):
                labels = mutable_args[tabs_index]
                mutable_args[tabs_index] = type(labels)(
                    translate(item, language) if isinstance(item, str) else item
                    for item in labels
                )

            for display_kwarg in ("placeholder", "help", "text"):
                display_value = kwargs.get(display_kwarg)
                if isinstance(display_value, str):
                    kwargs[display_kwarg] = translate(display_value, language)

            if __method in ("selectbox", "radio", "multiselect", "select_slider"):
                caller_format = kwargs.get("format_func")

                def localized_format(option, _formatter=caller_format, _language=language):
                    display = _formatter(option) if _formatter else option
                    if display is None:
                        return ""
                    # Streamlit format_func must return display text. Keep the
                    # original option (including numeric values) unchanged.
                    translated = translate(display, _language) if isinstance(display, str) else display
                    return str(translated)

                kwargs["format_func"] = localized_format

            return __original(*mutable_args, **kwargs)

        localized._sowia_localized = True
        setattr(target, method_name, localized)

    # Streamlit exports pre-bound functions at module level.
    for method_name in _LOCALIZABLE_STREAMLIT_CALLS:
        wrap_method(st_module, method_name, bound=False)

    # Sidebar, columns, tabs, forms and nested containers are DeltaGenerators.
    sidebar = getattr(st_module, "sidebar", None)
    if sidebar is not None:
        generator_type = type(sidebar)
        for method_name in _LOCALIZABLE_STREAMLIT_CALLS:
            wrap_method(generator_type, method_name, bound=True)
