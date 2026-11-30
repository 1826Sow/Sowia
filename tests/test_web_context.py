from web_context import build_web_context, prepare_web_sources


def test_prepare_web_sources_rejects_unsafe_urls_and_deduplicates():
    sources = prepare_web_sources([
        {"title": "A", "url": "https://example.test/page#section", "content": "Résumé"},
        {"title": "Duplicate", "url": "https://example.test/page", "content": "Autre"},
        {"title": "Unsafe", "url": "javascript:alert(1)", "content": "Ignore"},
        {"title": "B", "url": "http://other.test", "content": "Extrait"},
    ])

    assert [item["title"] for item in sources] == ["A", "B"]
    assert sources[0]["url"] == "https://example.test/page"


def test_prepare_web_sources_rejects_credentials_local_hosts_and_private_ips():
    sources = prepare_web_sources([
        {"title": "Credentials", "url": "https://trusted.example@evil.example/path"},
        {"title": "Localhost", "url": "http://localhost/admin"},
        {"title": "Private IP", "url": "http://192.168.1.10/private"},
        {"title": "Local suffix", "url": "http://printer.local/status"},
        {"title": "Public", "url": "https://news.example.org/article"},
    ])

    assert [item["title"] for item in sources] == ["Public"]
    assert sources[0]["domain"] == "news.example.org"


def test_prepare_web_sources_rejects_invalid_ports_and_whitespace():
    sources = prepare_web_sources([
        {"title": "Bad port", "url": "https://example.org:99999/path"},
        {"title": "Whitespace", "url": "https://example.org/a b"},
    ])
    assert sources == []


def test_prepare_web_sources_limits_results_and_excerpt_size():
    raw = [
        {"title": str(index), "url": f"https://example.test/{index}", "content": "x" * 2000}
        for index in range(8)
    ]
    sources = prepare_web_sources(raw)

    assert len(sources) == 5
    assert len(sources[0]["excerpt"]) == 1200


def test_build_web_context_explains_when_no_usable_sources_were_found():
    context = build_web_context([])

    assert "AUCUNE SOURCE EXPLOITABLE" in context
    assert "aucun résultat vérifiable" in context


def test_build_web_context_includes_source_urls_and_bounds_context():
    sources = prepare_web_sources([
        {"title": "Documentation", "url": "https://docs.example.test", "content": "Useful detail"}
    ])
    context = build_web_context(sources)

    assert "Documentation" in context
    assert "https://docs.example.test" in context
    assert "Useful detail" in context


def test_format_web_source_link_escapes_markdown_title_and_url_delimiters():
    from web_context import format_web_source_link

    link = format_web_source_link({
        "title": "Docs] (click here) [x]",
        "url": "https://example.test/a path?q=one&x=<tag>",
    })

    assert r"\\]" in link
    assert r"\\(" in link
    assert "(<https://example.test/a%20path?q=one&x=%3Ctag%3E>)" in link
