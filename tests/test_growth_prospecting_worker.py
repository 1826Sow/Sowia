from types import SimpleNamespace

import growth_prospecting_worker as worker


def test_safe_url_rejects_non_http():
    assert worker._safe_url("javascript:alert(1)") == ""
    assert worker._safe_url("https://example.com/a") == "https://example.com/a"


def test_organization_falls_back_to_domain():
    assert worker._organization("", "https://www.example.org/path") == "example.org"


def test_build_queries_covers_each_market_and_signal():
    queries = worker.build_queries(["France", "Canada"])
    assert len(queries) == 2 * len(worker.SIGNALS) * len(worker.OFFERS)
    assert {row[0] for row in queries} == {"France", "Canada"}


def test_persist_new_leads_deduplicates_without_overwriting():
    class Query:
        def __init__(self, table):
            self.table = table
            self.filters = {}

        def select(self, *_):
            return self

        def eq(self, key, value):
            self.filters[key] = value
            return self

        def execute(self):
            if self.table.mode == "read":
                return SimpleNamespace(data=[{"source_url": "https://old.example"}])
            self.table.inserted = self.table.payload
            return SimpleNamespace(data=[])

        def insert(self, payload):
            self.table.mode = "insert"
            self.table.payload = payload
            return self

    class Table:
        def __init__(self):
            self.mode = "read"
            self.inserted = None

        def select(self, *args):
            return Query(self)

        def insert(self, payload):
            return Query(self).insert(payload)

    class Client:
        def __init__(self):
            self.t = Table()

        def table(self, _):
            return self.t

    client = Client()
    leads = [
        {"organization": "Old", "source_url": "https://old.example"},
        {"organization": "New", "source_url": "https://new.example"},
    ]
    assert worker.persist_new_leads(client, "owner-uuid", leads) == 1
    assert len(client.t.inserted) == 1
    assert client.t.inserted[0]["organization"] == "New"
    assert client.t.inserted[0]["user_id"] == "owner-uuid"
