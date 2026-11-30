from pathlib import Path
import re


def test_signup_panel_is_open_by_default_for_new_visitors():
    source = Path("app.py").read_text(encoding="utf-8")
    assert (
        'with st.expander(translate_pre_auth("Créer un compte SOW IA — nouveau compte uniquement", language), expanded=True):' in source
        or 'with st.expander(translate_ui("Créer un compte SOW IA — nouveau compte uniquement", language), expanded=True):' in source
    )


def test_signup_feedback_uses_the_pre_authentication_language():
    source = Path("app.py").read_text(encoding="utf-8")
    assert (
        'st.success(translate_pre_auth("Demande d\'inscription envoyée.' in source
        or 'st.success(translate_ui("Demande d\'inscription envoyée.' in source
    )
    assert (
        'st.error(translate_pre_auth("Saisissez une adresse e-mail valide.", language))' in source
        or 'st.error(translate_ui("Saisissez une adresse e-mail valide.", language))' in source
    )
    assert 'translate_pre_auth("Connexion avec mot de passe", language)' in source
    assert 'translate_pre_auth("VALIDER", language)' in source
    assert re.search(r"(?<!complete_)email_magic_link\s*\(", source) is None
    assert "Connexion par e-mail" not in source


def test_prelogin_instructions_and_errors_are_translated_in_all_supported_languages():
    from i18n import LANGUAGES, translate

    phrases = (
        "Après avoir confirmé votre adresse e-mail, vous pourrez vous connecter directement avec votre mot de passe, sans attendre un nouveau lien e-mail.",
        "Votre adresse e-mail n'est pas encore confirmée. Ouvrez le message de confirmation envoyé par SOW IA, puis réessayez.",
        "Adresse publique HTTPS invalide. Ouvrez SOW IA depuis son adresse Streamlit officielle.",
        "Continuer avec GitHub",
        "La connexion GitHub n'a pas pu être préparée. Vérifiez la configuration de l'adresse HTTPS publique et du fournisseur GitHub dans Supabase.",
    )
    for language in LANGUAGES:
        for phrase in phrases:
            translated = translate(phrase, language, allow_fallback=False)
            if language == "Français":
                assert translated == phrase
            else:
                assert translated != phrase, (language, phrase)


def test_prelogin_static_auth_copy_uses_the_selected_language():
    source = Path("app.py").read_text(encoding="utf-8")
    phrases = (
        "Après avoir confirmé votre adresse e-mail",
        "Votre adresse e-mail n'est pas encore confirmée.",
        "Continuer avec GitHub",
        "Motif communiqué par le fournisseur : ",
        "Diagnostic de retour : ",
        "Diagnostic technique (sans identifiants) : ",
    )
    for phrase in phrases:
        position = source.find(phrase)
        assert position >= 0, phrase
        context = source[max(0, position - 300):position]
        assert ("translate_ui(" in context or "translate_pre_auth(" in context), phrase

from pathlib import Path


def test_password_recovery_ui_does_not_restore_public_email_magic_link_login():
    source = Path("app.py").read_text(encoding="utf-8")
    assert 'translate_pre_auth("Mot de passe oublié ?", language)' in source
    assert "request_password_recovery(supabase_client" in source
    assert "update_recovered_password(supabase_client" in source
    assert 'st.session_state["sowia_password_recovery_pending"] = True' in source
    assert re.search(r"(?<!complete_)email_magic_link\s*\(", source) is None


def test_password_recovery_translations_exist_for_all_non_french_languages():
    from i18n import LANGUAGES
    from pre_auth_i18n import translate_pre_auth

    phrase = "Mot de passe oublié ?"
    for language in LANGUAGES:
        translated = translate_pre_auth(phrase, language)
        if language == "Français":
            assert translated == phrase
        else:
            assert translated != phrase, language
