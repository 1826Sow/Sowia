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



def test_current_public_landing_copy_is_translated_in_all_supported_languages():
    cases = {
        "English": {
            "Votre espace de travail personnel sécurisé.": "Your secure personal workspace.",
            "PLATEFORME INTELLIGENTE · VISION INTERNATIONALE": "SMART PLATFORM · INTERNATIONAL VISION",
            "OUTILS DE DOCUMENTATION": "DOCUMENT TOOLS",
        },
        "Español": {
            "Votre espace de travail personnel sécurisé.": "Tu espacio de trabajo personal seguro.",
            "PLATEFORME INTELLIGENTE · VISION INTERNATIONALE": "PLATAFORMA INTELIGENTE · VISIÓN INTERNACIONAL",
            "OUTILS DE DOCUMENTATION": "HERRAMIENTAS DOCUMENTALES",
        },
        "中文": {
            "Votre espace de travail personnel sécurisé.": "您的安全个人工作空间。",
            "PLATEFORME INTELLIGENTE · VISION INTERNATIONALE": "智能平台 · 国际视野",
            "OUTILS DE DOCUMENTATION": "文档工具",
        },
        "Deutsch": {
            "Votre espace de travail personnel sécurisé.": "Ihr sicherer persönlicher Arbeitsbereich.",
            "PLATEFORME INTELLIGENTE · VISION INTERNATIONALE": "INTELLIGENTE PLATTFORM · INTERNATIONALE PERSPEKTIVE",
            "OUTILS DE DOCUMENTATION": "DOKUMENTENWERKZEUGE",
        },
        "العربية": {
            "Votre espace de travail personnel sécurisé.": "مساحة العمل الشخصية الآمنة الخاصة بك.",
            "PLATEFORME INTELLIGENTE · VISION INTERNATIONALE": "منصة ذكية · رؤية دولية",
            "OUTILS DE DOCUMENTATION": "أدوات المستندات",
        },
    }
    for language, translations in cases.items():
        for source, expected in translations.items():
            assert translate(source, language) == expected
            assert translate(source, language, allow_fallback=False) == expected


def test_current_landing_descriptions_are_translated_without_external_fallback():
    source = "Un espace de conversation et de prise de décision réfléchie."
    assert translate(source, "English", allow_fallback=False) == "A space for conversation and thoughtful decision-making."
    source = "Espaces dédiés au renseignement mondial, aux projets et à la collaboration."
    assert translate(source, "English", allow_fallback=False) == "Spaces dedicated to global intelligence, projects and collaboration."
