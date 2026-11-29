from i18n import translate

HUB_STRINGS = [
    "Connecté",
    "Non attribué",
    "Autorisé",
    "🧠 Continuer avec SOW IA",
    "↩ Reprendre mes échanges",
    "📄 Mes livrables & documents",
    "🤝 Construisons des partenariats utiles et durables",
    "🔎 Une approche transparente",
    "Les informations, sources, limites et validations humaines doivent rester visibles.",
    "Notre priorité : des partenariats vérifiables, des objectifs mesurables et une création de valeur réciproque.",
]


def test_hub_visible_strings_are_translated_in_every_supported_language():
    for language in ("English", "Español", "中文", "Deutsch", "العربية"):
        for value in HUB_STRINGS:
            translated = translate(value, language)
            assert translated != value, (language, value)


def test_hub_dynamic_values_are_translated_to_english():
    assert translate("Personnel", "English") == "Personal"
    assert translate("Connecté", "English") == "Connected"
    assert translate("Non attribué", "English") == "Not assigned"


def test_hub_partnership_copy_is_translated_to_english():
    assert translate("SOW IA développe une plateforme destinée à simplifier le travail, éclairer les décisions et créer de nouvelles opportunités.", "English").startswith("SOW IA is developing")
    assert translate("Notre priorité : des partenariats vérifiables, des objectifs mesurables et une création de valeur réciproque.", "English").startswith("Our priority:")
