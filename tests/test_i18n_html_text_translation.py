"""Ensure HTML-backed dashboard copy is translated without touching arbitrary content."""

from i18n import translate
from i18n_streamlit import _translate_html_text_nodes, _translate_markdown_text


def test_html_text_nodes_translate_exact_catalogue_entries_only():
    html = (
        '<div class="partner-intro" data-label="Mes échanges &amp; projets">'
        '<h3>Construisons des partenariats utiles et durables</h3>'
        '<p>Un point d’entrée unique pour vos outils personnels, vos activités professionnelles et les services réservés à l’administration.</p>'
        '<span>Texte libre saisi par un utilisateur</span>'
        '</div>'
    )

    result = _translate_html_text_nodes(html, "English", translate)

    assert "Let's build useful and lasting partnerships" in result
    assert "A single entry point for your personal tools" in result
    assert "Texte libre saisi par un utilisateur" in result
    assert 'class="partner-intro"' in result
    assert 'data-label="Mes échanges &amp; projets"' in result


def test_markdown_html_translation_preserves_structure_and_translates_visible_copy():
    html = (
        '<section><div class="sowia-command-kicker">CENTRE DE PILOTAGE PERSONNEL</div>'
        '<p>Vos outils quotidiens, votre mémoire et vos documents privés.</p></section>'
    )

    result = _translate_markdown_text(html, "English", translate)

    assert "PERSONAL CONTROL CENTER" in result
    assert "Your everyday tools, memory and private documents." in result
    assert "<section>" in result
    assert 'class="sowia-command-kicker"' in result
