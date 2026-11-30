"""Exact translations for legacy pre-authentication landing-page copy.

The login page is a first-contact surface: it must never depend on an external
translation service being reachable. Known legacy wording is mapped locally.
Unknown/user-authored text is preserved unchanged.
"""
from i18n import LANGUAGES, translate as _translate

# Older variants still present in browser captures and older app revisions.
# The canonical current wording remains in i18n.py.
_LEGACY = {
    "English": {
        "Votre espace de travail personnel sécurisé.": "Your secure personal workspace.",
        "PLATEFORME INTELLIGENTE · VISION INTERNATIONALE": "SMART PLATFORM · INTERNATIONAL VISION",
        "Explorez SOW IA : un espace numérique réunissant l’assistance par IA, l’aide à la décision, les outils documentaires et des espaces dédiés aux projets et à la collaboration.": "Explore SOW IA: a digital space bringing together AI assistance, decision support, document tools, and dedicated spaces for projects and collaboration.",
        "Découvrez l'Assistant IA, les outils PDF et le laboratoire PDF, SOW IA GLOBAL INTELLIGENCE, GLOBAL PORTFOLIO CONTROL, Night Exchange et Final Tech.": "Discover the AI Assistant, PDF tools and PDF Lab, SOW IA GLOBAL INTELLIGENCE, GLOBAL PORTFOLIO CONTROL, Night Exchange and Final Tech.",
        "Créez un compte ou connectez-vous pour accéder à votre espace de travail personnel sécurisé. Certaines fonctionnalités et certains services peuvent nécessiter un abonnement Premium.": "Create an account or sign in to access your secure personal workspace. Some features and services may require a Premium subscription.",
        "Un espace de conversation et de prise de décision réfléchie.": "A space for conversation and thoughtful decision-making.",
        "OUTILS DE DOCUMENTATION": "DOCUMENT TOOLS",
        "Importez, lisez et convertissez des documents PDF et des images.": "Import, read and convert PDF documents and images.",
        "Espaces dédiés au renseignement mondial, aux projets et à la collaboration.": "Dedicated spaces for global intelligence, projects and collaboration.",
        "Statut du rappel de connexion : ": "Sign-in callback status: ",
        "aucune réponse de connexion reçue": "no sign-in response received",
        "Connectez-vous avec l'adresse e-mail déjà associée à votre compte SOW IA : utilisez votre mot de passe ou demandez un lien sécurisé à usage unique. Aucun compte GitHub n'est requis.": "Sign in with the email address already linked to your SOW IA account: use your password or request a secure one-time link. No GitHub account is required.",
        "Créez votre compte avec votre adresse e-mail. Vous recevez un message pour confirmer cette adresse avant de vous connecter.": "Create your account with your email address. You will receive a message to confirm it before signing in.",
    },
    "Español": {
        "Votre espace de travail personnel sécurisé.": "Tu espacio de trabajo personal seguro.",
        "PLATEFORME INTELLIGENTE · VISION INTERNATIONALE": "PLATAFORMA INTELIGENTE · VISIÓN INTERNACIONAL",
        "Explorez SOW IA : un espace numérique réunissant l’assistance par IA, l’aide à la décision, les outils documentaires et des espaces dédiés aux projets et à la collaboration.": "Explora SOW IA: un espacio digital que reúne asistencia de IA, apoyo a la toma de decisiones, herramientas documentales y espacios dedicados a proyectos y colaboración.",
        "Découvrez l'Assistant IA, les outils PDF et le laboratoire PDF, SOW IA GLOBAL INTELLIGENCE, GLOBAL PORTFOLIO CONTROL, Night Exchange et Final Tech.": "Descubre el Asistente IA, las herramientas PDF y el Laboratorio PDF, SOW IA GLOBAL INTELLIGENCE, GLOBAL PORTFOLIO CONTROL, Night Exchange y Final Tech.",
        "Créez un compte ou connectez-vous pour accéder à votre espace de travail personnel sécurisé. Certaines fonctionnalités et certains services peuvent nécessiter un abonnement Premium.": "Crea una cuenta o inicia sesión para acceder a tu espacio de trabajo personal seguro. Algunas funciones y servicios pueden requerir una suscripción Premium.",
        "Un espace de conversation et de prise de décision réfléchie.": "Un espacio de conversación y toma de decisiones reflexiva.",
        "OUTILS DE DOCUMENTATION": "HERRAMIENTAS DOCUMENTALES",
        "Importez, lisez et convertissez des documents PDF et des images.": "Importa, lee y convierte documentos PDF e imágenes.",
        "Espaces dédiés au renseignement mondial, aux projets et à la collaboration.": "Espacios dedicados a la inteligencia global, los proyectos y la colaboración.",
        "Statut du rappel de connexion : ": "Estado de respuesta de inicio de sesión: ",
        "aucune réponse de connexion reçue": "no se recibió respuesta de inicio de sesión",
        "Connectez-vous avec l'adresse e-mail déjà associée à votre compte SOW IA : utilisez votre mot de passe ou demandez un lien sécurisé à usage unique. Aucun compte GitHub n'est requis.": "Inicia sesión con el correo electrónico asociado a tu cuenta de SOW IA: utiliza tu contraseña o solicita un enlace seguro de un solo uso. No necesitas una cuenta de GitHub.",
        "Créez votre compte avec votre adresse e-mail. Vous recevez un message pour confirmer cette adresse avant de vous connecter.": "Crea tu cuenta con tu dirección de correo electrónico. Recibirás un mensaje para confirmar la dirección antes de iniciar sesión.",
    },
    "中文": {
        "Votre espace de travail personnel sécurisé.": "您的安全个人工作空间。",
        "PLATEFORME INTELLIGENTE · VISION INTERNATIONALE": "智能平台 · 国际视野",
        "Explorez SOW IA : un espace numérique réunissant l’assistance par IA, l’aide à la décision, les outils documentaires et des espaces dédiés aux projets et à la collaboration.": "探索 SOW IA：集人工智能辅助、决策支持、文档工具以及项目与协作专属空间于一体的数字平台。",
        "Découvrez l'Assistant IA, les outils PDF et le laboratoire PDF, SOW IA GLOBAL INTELLIGENCE, GLOBAL PORTFOLIO CONTROL, Night Exchange et Final Tech.": "了解人工智能助手、PDF 工具和 PDF 实验室，以及 SOW IA GLOBAL INTELLIGENCE、GLOBAL PORTFOLIO CONTROL、Night Exchange 和 Final Tech。",
        "Créez un compte ou connectez-vous pour accéder à votre espace de travail personnel sécurisé. Certaines fonctionnalités et certains services peuvent nécessiter un abonnement Premium.": "创建账户或登录以访问您的安全个人工作空间。部分功能和服务可能需要 Premium 订阅。",
        "Un espace de conversation et de prise de décision réfléchie.": "用于交流和审慎决策的空间。",
        "OUTILS DE DOCUMENTATION": "文档工具",
        "Importez, lisez et convertissez des documents PDF et des images.": "导入、阅读并转换 PDF 文档和图片。",
        "Espaces dédiés au renseignement mondial, aux projets et à la collaboration.": "面向全球情报、项目和协作的专属空间。",
        "Statut du rappel de connexion : ": "登录回调状态：",
        "aucune réponse de connexion reçue": "未收到登录响应",
        "Connectez-vous avec l'adresse e-mail déjà associée à votre compte SOW IA : utilisez votre mot de passe ou demandez un lien sécurisé à usage unique. Aucun compte GitHub n'est requis.": "请使用已关联 SOW IA 账户的电子邮箱登录：输入密码或申请安全的一次性登录链接。无需 GitHub 账户。",
        "Créez votre compte avec votre adresse e-mail. Vous recevez un message pour confirmer cette adresse avant de vous connecter.": "使用您的电子邮箱创建账户。您将收到一封确认邮件，确认后即可登录。",
    },
    "Deutsch": {
        "Votre espace de travail personnel sécurisé.": "Ihr sicherer persönlicher Arbeitsbereich.",
        "PLATEFORME INTELLIGENTE · VISION INTERNATIONALE": "INTELLIGENTE PLATTFORM · INTERNATIONALE VISION",
        "Explorez SOW IA : un espace numérique réunissant l’assistance par IA, l’aide à la décision, les outils documentaires et des espaces dédiés aux projets et à la collaboration.": "Entdecken Sie SOW IA: einen digitalen Raum mit KI-Unterstützung, Entscheidungshilfen, Dokumentenwerkzeugen und Bereichen für Projekte und Zusammenarbeit.",
        "Découvrez l'Assistant IA, les outils PDF et le laboratoire PDF, SOW IA GLOBAL INTELLIGENCE, GLOBAL PORTFOLIO CONTROL, Night Exchange et Final Tech.": "Entdecken Sie den KI-Assistenten, PDF-Werkzeuge und das PDF-Labor sowie SOW IA GLOBAL INTELLIGENCE, GLOBAL PORTFOLIO CONTROL, Night Exchange und Final Tech.",
        "Créez un compte ou connectez-vous pour accéder à votre espace de travail personnel sécurisé. Certaines fonctionnalités et certains services peuvent nécessiter un abonnement Premium.": "Erstellen Sie ein Konto oder melden Sie sich an, um Ihren sicheren persönlichen Arbeitsbereich zu nutzen. Einige Funktionen und Dienste erfordern möglicherweise ein Premium-Abonnement.",
        "Un espace de conversation et de prise de décision réfléchie.": "Ein Bereich für Dialog und durchdachte Entscheidungsfindung.",
        "OUTILS DE DOCUMENTATION": "DOKUMENTENWERKZEUGE",
        "Importez, lisez et convertissez des documents PDF et des images.": "Importieren, lesen und konvertieren Sie PDF-Dokumente und Bilder.",
        "Espaces dédiés au renseignement mondial, aux projets et à la collaboration.": "Bereiche für globale Informationen, Projekte und Zusammenarbeit.",
        "Statut du rappel de connexion : ": "Status der Anmelderückkehr: ",
        "aucune réponse de connexion reçue": "keine Anmeldeantwort empfangen",
        "Connectez-vous avec l'adresse e-mail déjà associée à votre compte SOW IA : utilisez votre mot de passe ou demandez un lien sécurisé à usage unique. Aucun compte GitHub n'est requis.": "Melden Sie sich mit der E-Mail-Adresse Ihres SOW-IA-Kontos an: Verwenden Sie Ihr Passwort oder fordern Sie einen sicheren Einmal-Link an. Ein GitHub-Konto ist nicht erforderlich.",
        "Créez votre compte avec votre adresse e-mail. Vous recevez un message pour confirmer cette adresse avant de vous connecter.": "Erstellen Sie Ihr Konto mit Ihrer E-Mail-Adresse. Sie erhalten eine Nachricht zur Bestätigung, bevor Sie sich anmelden.",
    },
    "العربية": {
        "Votre espace de travail personnel sécurisé.": "مساحة عملك الشخصية الآمنة.",
        "PLATEFORME INTELLIGENTE · VISION INTERNATIONALE": "منصة ذكية · رؤية دولية",
        "Explorez SOW IA : un espace numérique réunissant l’assistance par IA, l’aide à la décision, les outils documentaires et des espaces dédiés aux projets et à la collaboration.": "استكشف SOW IA: مساحة رقمية تجمع بين المساعدة بالذكاء الاصطناعي ودعم اتخاذ القرار وأدوات المستندات ومساحات مخصصة للمشاريع والتعاون.",
        "Découvrez l'Assistant IA, les outils PDF et le laboratoire PDF, SOW IA GLOBAL INTELLIGENCE, GLOBAL PORTFOLIO CONTROL, Night Exchange et Final Tech.": "اكتشف المساعد الذكي وأدوات PDF ومختبر PDF، بالإضافة إلى SOW IA GLOBAL INTELLIGENCE وGLOBAL PORTFOLIO CONTROL وNight Exchange وFinal Tech.",
        "Créez un compte ou connectez-vous pour accéder à votre espace de travail personnel sécurisé. Certaines fonctionnalités et certains services peuvent nécessiter un abonnement Premium.": "أنشئ حسابًا أو سجّل الدخول للوصول إلى مساحة عملك الشخصية الآمنة. قد تتطلب بعض الميزات والخدمات اشتراك Premium.",
        "Un espace de conversation et de prise de décision réfléchie.": "مساحة للحوار واتخاذ القرارات المدروسة.",
        "OUTILS DE DOCUMENTATION": "أدوات المستندات",
        "Importez, lisez et convertissez des documents PDF et des images.": "استورد مستندات PDF والصور واقرأها وحوّلها.",
        "Espaces dédiés au renseignement mondial, aux projets et à la collaboration.": "مساحات مخصصة للمعلومات العالمية والمشاريع والتعاون.",
        "Statut du rappel de connexion : ": "حالة استجابة تسجيل الدخول: ",
        "aucune réponse de connexion reçue": "لم يتم استلام استجابة تسجيل الدخول",
        "Connectez-vous avec l'adresse e-mail déjà associée à votre compte SOW IA : utilisez votre mot de passe ou demandez un lien sécurisé à usage unique. Aucun compte GitHub n'est requis.": "سجّل الدخول باستخدام البريد الإلكتروني المرتبط بحساب SOW IA: استخدم كلمة المرور أو اطلب رابط دخول آمنًا لمرة واحدة. لا تحتاج إلى حساب GitHub.",
        "Créez votre compte avec votre adresse e-mail. Vous recevez un message pour confirmer cette adresse avant de vous connecter.": "أنشئ حسابك باستخدام بريدك الإلكتروني. ستتلقى رسالة لتأكيد العنوان قبل تسجيل الدخول.",
    },
}

# Reviewed translations for the pre-authentication interface.
_CURRENT = {
    "English": {
        "Votre espace personnel sécurisé.": "Your secure personal space.",
        "PLATEFORME INTELLIGENTE · VISION INTERNATIONALE": "SMART PLATFORM · INTERNATIONAL VISION",
        "Connexion à SOW IA": "Sign in to SOW IA",
        "Adresse e-mail": "Email address",
        "Mot de passe": "Password",
        "VALIDER": "SIGN IN"
    },
    "Español": {
        "Votre espace personnel sécurisé.": "Tu espacio personal seguro.",
        "PLATEFORME INTELLIGENTE · VISION INTERNATIONALE": "PLATAFORMA INTELIGENTE · VISIÓN INTERNACIONAL",
        "Connexion à SOW IA": "Iniciar sesión en SOW IA",
        "Adresse e-mail": "Correo electrónico",
        "Mot de passe": "Contraseña",
        "VALIDER": "INICIAR SESIÓN"
    },
    "中文": {
        "Votre espace personnel sécurisé.": "您的安全个人空间。",
        "PLATEFORME INTELLIGENTE · VISION INTERNATIONALE": "智能平台 · 国际视野",
        "Connexion à SOW IA": "登录 SOW IA",
        "Adresse e-mail": "电子邮箱",
        "Mot de passe": "密码",
        "VALIDER": "登录"
    },
    "Deutsch": {
        "Votre espace personnel sécurisé.": "Ihr sicherer persönlicher Bereich.",
        "PLATEFORME INTELLIGENTE · VISION INTERNATIONALE": "INTELLIGENTE PLATTFORM · INTERNATIONALE VISION",
        "Connexion à SOW IA": "Bei SOW IA anmelden",
        "Adresse e-mail": "E-Mail-Adresse",
        "Mot de passe": "Passwort",
        "VALIDER": "ANMELDEN"
    },
    "العربية": {
        "Votre espace personnel sécurisé.": "مساحتك الشخصية الآمنة.",
        "PLATEFORME INTELLIGENTE · VISION INTERNATIONALE": "منصة ذكية · رؤية دولية",
        "Connexion à SOW IA": "تسجيل الدخول إلى SOW IA",
        "Adresse e-mail": "البريد الإلكتروني",
        "Mot de passe": "كلمة المرور",
        "VALIDER": "تسجيل الدخول"
    }
}


def translate_pre_auth(text: str, language: str = "Français") -> str:
    """Translate a pre-auth UI string locally, consistently, in all six languages."""
    source = str(text).replace("SOWIA", "SOW IA").replace("Sowia", "SOW IA")
    if language not in LANGUAGES:
        language = "Français"
    if language == "Français":
        return source
    # Reviewed local translations only; no machine translation on the login page.
    current = _CURRENT.get(language, {}).get(source)
    if current is not None:
        return current
    translated = _translate(source, language, allow_fallback=False)
    if translated != source:
        return translated
    legacy = _LEGACY.get(language, {}).get(source)
    if legacy is not None:
        return legacy
    return source
