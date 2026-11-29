"""Language selection must be respected before and after authentication."""

from i18n import resolve_ui_language


def test_pre_login_language_is_used_before_sign_in():
    assert resolve_ui_language({"sowia_pre_auth_language": "English"}) == "English"


def test_authenticated_account_language_takes_precedence():
    assert resolve_ui_language({
        "sowia_pre_auth_language": "English",
        "sowia_language": "Français",
    }) == "Français"


def test_missing_language_defaults_to_french():
    assert resolve_ui_language({}) == "Français"


def test_empty_account_language_falls_back_to_pre_login_choice():
    assert resolve_ui_language({
        "sowia_language": "",
        "sowia_pre_auth_language": "Español",
    }) == "Español"
