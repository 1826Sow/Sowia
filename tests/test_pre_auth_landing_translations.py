from i18n import translate


def test_pre_auth_landing_copy_uses_selected_language():
    source = "Votre espace personnel sécurisé."
    assert translate(source, "English") == "Your secure personal workspace."
    assert translate(source, "Español") == "Tu espacio personal seguro."
    assert translate(source, "中文") == "您的安全个人工作空间。"
    assert translate(source, "Deutsch") == "Ihr sicherer persönlicher Arbeitsbereich."
    assert translate(source, "العربية") == "مساحتك الشخصية الآمنة."


def test_legacy_pre_auth_landing_copy_is_translated():
    source = (
        "Explorez SOW IA : un espace numérique réunissant l’assistance par IA, "
        "l’aide à la décision, les outils documentaires et des espaces dédiés "
        "aux projets et à la collaboration."
    )
    assert translate(source, "English").startswith("Explore SOW IA:")
    assert translate(source, "Español").startswith("Explora SOW IA:")
    assert translate(source, "Deutsch").startswith("Entdecken Sie SOW IA:")


def test_pre_auth_authentication_feedback_uses_selected_language():
    source = "Adresse de retour sécurisée : "
    assert translate(source, "English") == "Secure return address: "
    assert translate(source, "Español") == "Dirección de retorno segura: "
