import pytest

from pre_auth_i18n import translate_pre_auth


LEGACY_CASES = [
    (
        "Votre espace de travail personnel sécurisé.",
        {
            "Français": "Votre espace de travail personnel sécurisé.",
            "English": "Your secure personal workspace.",
            "Español": "Tu espacio de trabajo personal seguro.",
            "中文": "您的安全个人工作空间。",
            "Deutsch": "Ihr sicherer persönlicher Arbeitsbereich.",
            "العربية": "مساحة عملك الشخصية الآمنة.",
        },
    ),
    (
        "PLATEFORME INTELLIGENTE · VISION INTERNATIONALE",
        {
            "Français": "PLATEFORME INTELLIGENTE · VISION INTERNATIONALE",
            "English": "SMART PLATFORM · INTERNATIONAL VISION",
            "Español": "PLATAFORMA INTELIGENTE · VISIÓN INTERNACIONAL",
            "中文": "智能平台 · 国际视野",
            "Deutsch": "INTELLIGENTE PLATTFORM · INTERNATIONALE PERSPEKTIVE",
            "العربية": "منصة ذكية · رؤية دولية",
        },
    ),
    (
        "OUTILS DE DOCUMENTATION",
        {
            "Français": "OUTILS DE DOCUMENTATION",
            "English": "DOCUMENT TOOLS",
            "Español": "HERRAMIENTAS DOCUMENTALES",
            "中文": "文档工具",
            "Deutsch": "DOKUMENTENWERKZEUGE",
            "العربية": "أدوات المستندات",
        },
    ),
    (
        "Un espace de conversation et de prise de décision réfléchie.",
        {
            "Français": "Un espace de conversation et de prise de décision réfléchie.",
            "English": "A space for conversation and thoughtful decision-making.",
            "Español": "Un espacio de conversación y toma de decisiones reflexiva.",
            "中文": "用于交流和审慎决策的空间。",
            "Deutsch": "Ein Bereich für Dialog und durchdachte Entscheidungsfindung.",
            "العربية": "مساحة للحوار واتخاذ القرارات المدروسة.",
        },
    ),
]


@pytest.mark.parametrize("source,translations", LEGACY_CASES)
@pytest.mark.parametrize("language", ["Français", "English", "Español", "中文", "Deutsch", "العربية"])
def test_legacy_landing_labels_are_localized_in_every_supported_language(source, translations, language):
    assert translate_pre_auth(source, language) == translations[language]


@pytest.mark.parametrize(
    "source",
    [
        "Explorez SOW IA : un espace numérique réunissant l’assistance par IA, l’aide à la décision, les outils documentaires et des espaces dédiés aux projets et à la collaboration.",
        "Découvrez l'Assistant IA, les outils PDF et le laboratoire PDF, SOW IA GLOBAL INTELLIGENCE, GLOBAL PORTFOLIO CONTROL, Night Exchange et Final Tech.",
        "Créez un compte ou connectez-vous pour accéder à votre espace de travail personnel sécurisé. Certaines fonctionnalités et certains services peuvent nécessiter un abonnement Premium.",
        "Importez, lisez et convertissez des documents PDF et des images.",
        "Espaces dédiés au renseignement mondial, aux projets et à la collaboration.",
        "Connectez-vous avec l'adresse e-mail déjà associée à votre compte SOW IA : utilisez votre mot de passe ou demandez un lien sécurisé à usage unique. Aucun compte GitHub n'est requis.",
    ],
)
@pytest.mark.parametrize("language", ["English", "Español", "中文", "Deutsch", "العربية"])
def test_full_legacy_landing_paragraphs_never_fall_back_to_french(source, language):
    result = translate_pre_auth(source, language)
    assert result != source
    assert result.strip()


def test_french_is_preserved_and_unknown_user_copy_is_not_rewritten():
    assert translate_pre_auth("Texte personnalisé", "Français") == "Texte personnalisé"
    assert translate_pre_auth("User supplied content", "English") == "User supplied content"
