from i18n_streamlit import get_streamlit_language


def test_pre_auth_screen_uses_selected_language():
    state = {"sowia_pre_auth_language": "English"}
    assert get_streamlit_language(state) == "English"


def test_authenticated_screen_prefers_account_language():
    state = {
        "sowia_authenticated_user_id": "user-1",
        "sowia_language": "Deutsch",
        "sowia_pre_auth_language": "English",
    }
    assert get_streamlit_language(state) == "Deutsch"


def test_language_defaults_to_french_without_a_selection():
    assert get_streamlit_language({}) == "Français"
