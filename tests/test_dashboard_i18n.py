import pytest

from i18n import LANGUAGES, translate


@pytest.mark.parametrize("source", [
    "Un point d’entrée unique pour vos outils personnels, vos activités professionnelles et les services réservés à l’administration.",
    "Reprenez votre activité",
    "Vos derniers projets et échanges dans l’espace actif.",
    "Projets récents",
    "Échanges récents",
    "Actions rapides",
    "Choisissez une tâche : le message sera préparé dans l’assistant, sans être envoyé automatiquement.",
    "Retrouvez vos conversations, reprenez vos travaux, accédez à vos documents et gardez vos projets au même endroit.",
    "Les données restent isolées entre vos espaces Personnel et Professionnel.",
    "Les anciens échanges et les fichiers existants ne sont pas importés automatiquement.",
    "Gérez vos projets, leurs statuts et les livrables associés.",
    "Votre espace professionnel Premium est disponible. Les données restent séparées de l’espace Personnel.",
    "Indicateurs professionnels",
    "Moteur de priorisation SOW IA",
    "Action à évaluer",
    "État de conformité",
    "Aucune action évaluée dans cette session. Ajoutez une première action pour commencer.",
    "Construisons des partenariats utiles et durables",
    "Une approche transparente",
    "Une plateforme évolutive",
    "Une ambition ouverte",
])
@pytest.mark.parametrize("language", LANGUAGES[1:])
def test_dashboard_copy_is_translated_in_every_supported_language(source, language):
    translated = translate(source, language)
    assert translated
    assert translated != source, f"{source!r} is untranslated for {language}"
