from i18n import translate


def test_pre_auth_landing_copy_has_exact_english_translations():
    cases = {
        "Votre espace personnel sécurisé.": "Your secure personal space.",
        "PLATEFORME INTELLIGENTE · VISION INTERNATIONALE": "SMART PLATFORM · INTERNATIONAL VISION",
        "Explorez SOW IA : un espace numérique qui réunit assistance par intelligence artificielle, aide à la décision, outils documentaires et espaces dédiés aux projets et aux échanges.": "Explore SOW IA: a digital space bringing together AI assistance, decision support, document tools, and dedicated spaces for projects and collaboration.",
        "Découvrez notamment l’Assistant IA, les outils PDF et le Laboratoire PDF, SOWIA GLOBAL INTELLIGENCE, GLOBAL PORTFOLIO CONTROL, Night Exchange et Final Tech.": "Discover the AI Assistant, PDF tools and PDF Lab, SOW IA GLOBAL INTELLIGENCE, GLOBAL PORTFOLIO CONTROL, Night Exchange and Final Tech.",
        "Créez votre compte ou connectez-vous pour accéder à votre espace personnel sécurisé. Certaines fonctionnalités et certains services peuvent nécessiter un abonnement Premium.": "Create an account or sign in to access your secure personal workspace. Some features and services may require a Premium subscription.",
        "Un espace de dialogue et d’aide à la réflexion.": "A space for conversation and thoughtful decision-making.",
        "OUTILS DE DOCUMENTATION": "DOCUMENTATION TOOLS",
        "Importez, lisez et convertissez des documents et des images PDF.": "Import, read, and convert PDF documents and images.",
        "Espaces dédiés au renseignement mondial, aux projets et à la collaboration.": "Spaces dedicated to global intelligence, projects, and collaboration.",
        "Connexion à SOW IA": "Sign in to SOW IA",
        "Connectez-vous avec l’adresse e-mail déjà associée à votre compte SOW IA : utilisez votre mot de passe ou demandez un lien sécurisé à usage unique. Aucun compte GitHub n’est requis.": "Sign in with the email address already linked to your SOW IA account: use your password or request a secure one-time link. No GitHub account is required.",
        "Connexion avec mot de passe": "Sign in with password",
        "Adresse e-mail de votre compte SOW IA": "Email address for your SOW IA account",
    }
    for source, expected in cases.items():
        assert translate(source, "English") == expected


def test_pre_auth_landing_copy_stays_french_in_french():
    source = "OUTILS DE DOCUMENTATION"
    assert translate(source, "Français") == source
