from i18n import translate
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


def test_pre_auth_landing_copy_uses_the_selected_english_language():
    state = {"sowia_pre_auth_language": "English"}
    language = get_streamlit_language(state)
    assert translate("Votre espace personnel sécurisé.", language) == "Your secure personal workspace."
    assert translate("PLATEFORME INTELLIGENTE · VISION INTERNATIONALE", language) == "SMART PLATFORM · INTERNATIONAL VISION"
