import pytest

from memory_engine import build_agent_memory_context, select_relevant_memories


def test_retrieval_prioritises_relevant_memory_and_keeps_project_context():
    memories = [
        "Préférence : réponses courtes.",
        "Projet actif : SOW IA. Statut : En cours. Architecture mémoire.",
        "Le projet SOWKEYS concerne un ebook de cuisine.",
    ]
    result = select_relevant_memories(memories, "architecture mémoire SOW IA")
    assert result[0].startswith("Projet actif :")
    assert any("architecture mémoire" in item.casefold() for item in result)


def test_generic_query_preserves_source_order_and_removes_duplicates():
    memories = ["Premier fait", "Deuxième fait", "Premier fait"]
    assert select_relevant_memories(memories) == ["Premier fait", "Deuxième fait"]


def test_context_is_bounded_by_item_and_character_limits():
    result = select_relevant_memories(["a" * 9000, "b" * 9000], max_items=1, max_chars=500)
    assert len(result) == 1
    assert len(result[0]) == 500


def test_agent_entry_point_uses_same_scoped_retrieval():
    records = [{"content": "Le développeur travaille sur la mémoire SOW IA."}]
    result = build_agent_memory_context(records, "développeur mémoire")
    assert result == ["Le développeur travaille sur la mémoire SOW IA."]


def test_metadata_title_and_tags_make_memory_discoverable():
    memories = [
        {"content": "La procédure explique les accès.", "title": "Sécurité Supabase",
         "tags": ["RLS", "authentification"]},
        {"content": "Recette de cuisine."},
    ]
    result = select_relevant_memories(memories, "authentification Supabase")
    assert result == ["La procédure explique les accès."]


def test_metadata_is_used_for_search_but_not_injected_into_prompt():
    note = {
        "content": "La note décrit les contrôles de permission.",
        "category": "Développement agents IA",
        "document_name": "Guide API SQL",
    }
    result = build_agent_memory_context([note], "Guide API SQL")
    assert result == [note["content"]]
    assert "Guide API SQL" not in result[0]


def test_short_technical_terms_and_accent_variants_are_searchable():
    note = {"content": "Le système gère les interfaces et documents.", "tags": ["API", "PDF", "Évry"]}
    assert select_relevant_memories([note], "api pdf Evry") == [note["content"]]


def test_body_match_ranks_above_metadata_only_match():
    memories = [
        {"content": "Le document concerne les réglages du compte.", "title": "API"},
        {"content": "L'API expose les outils du développeur."},
    ]
    result = select_relevant_memories(memories, "API développeur")
    assert result[0] == memories[1]["content"]


def test_project_context_remains_pinned_even_when_metadata_matches_other_note():
    memories = [
        {"content": "Une note sur les rapports.", "tags": ["finance"]},
        "Projet actif : SOW IA. Architecture des agents.",
    ]
    result = select_relevant_memories(memories, "finance")
    assert result[0].startswith("Projet actif :")


def test_generic_agent_context_preserves_source_order():
    records = [
        {"content": "Premier fait", "title": "Guide"},
        {"content": "Deuxième fait", "tags": ["technique"]},
    ]
    assert build_agent_memory_context(records) == ["Premier fait", "Deuxième fait"]


def test_empty_inputs_are_safe():
    assert select_relevant_memories(None) == []
    assert select_relevant_memories(["   "], "mémoire") == []


def test_retrieval_does_not_mutate_authorized_memory_records():
    record = {"content": "Mémoire SOW IA.", "title": "Architecture"}
    original = dict(record)
    build_agent_memory_context([record], "architecture")
    assert record == original


@pytest.mark.parametrize(
    ("memory", "query"),
    [
        ("SOW IA 支持长期保存项目记忆与重要决定。", "长期记忆"),
        ("SOW IA는 프로젝트의 장기기억과 중요한 결정을 저장합니다.", "장기기억"),
        ("SOW IA はプロジェクトの長期記憶と重要な決定を保存します。", "長期記憶"),
    ],
)
def test_memory_search_matches_cjk_phrases_without_spaces(memory, query):
    assert select_relevant_memories([memory], query) == [memory]


def test_cjk_tokenization_keeps_existing_latin_technical_search():
    memory = "SOW IA stores API and PDF project notes."
    assert select_relevant_memories([memory], "API PDF") == [memory]


def test_french_query_finds_english_memory_and_reverse():
    english_note = {"content": "The account email and login details are configured."}
    french_note = {"content": "Le projet conserve les préférences et la mémoire."}
    assert select_relevant_memories([english_note], "courriel connexion") == [english_note["content"]]
    assert select_relevant_memories([french_note], "project memory preference") == [french_note["content"]]


def test_cross_language_retrieval_keeps_unrelated_notes_out():
    memories = [
        {"content": "The account email is configured."},
        {"content": "La recette de cuisine est enregistrée."},
    ]
    assert select_relevant_memories(memories, "courriel") == [memories[0]["content"]]


def test_cross_language_retrieval_does_not_inject_search_metadata():
    note = {"content": "La procédure explique les étapes de sécurité.", "title": "Account login"}
    assert select_relevant_memories([note], "connexion") == [note["content"]]


def test_project_context_includes_deliverable_titles_without_exposing_urls():
    from memory_engine import build_project_memory_context

    project = {
        "title": "SOW IA",
        "status": "En cours",
        "description": "Reprendre la mémoire contextuelle.",
        "deliverables": [
            {"title": "Guide mémoire", "url": "https://example.com/private-guide"},
            "Version de test",
            {"title": "Guide mémoire", "url": "https://example.com/duplicate"},
        ],
        "metadata": {"private_note": "Ne pas injecter"},
    }
    context = build_project_memory_context(project)
    assert context.startswith("Projet actif : SOW IA. Statut : En cours.")
    assert "Reprendre la mémoire contextuelle." in context
    assert "Guide mémoire" in context
    assert "Version de test" in context
    assert context.count("Guide mémoire") == 1
    assert "https://" not in context
    assert "private_note" not in context
    assert "Ne pas injecter" not in context


def test_project_context_is_bounded_and_rejects_missing_title():
    from memory_engine import build_project_memory_context

    assert build_project_memory_context({"description": "Sans titre"}) == ""
    context = build_project_memory_context(
        {
            "title": "Projet",
            "description": "x" * 5000,
            "deliverables": [{"title": "Plan de reprise", "url": "https://example.com"}],
        },
    )
    assert len(context) <= 4000
    assert "Plan de reprise" in context
    assert len(build_project_memory_context({"title": "Projet", "description": "x" * 5000}, max_chars=300)) == 300
