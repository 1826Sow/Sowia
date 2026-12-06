import json
import base64
import unittest

from personal_data_export import (
    build_personal_data_export,
    serialize_personal_data_export,
)


class FakeResponse:
    def __init__(self, data):
        self.data = data


class FakeQuery:
    def __init__(self, client, table):
        self.client = client
        self.table_name = table
        self.filters = []
        self.columns = None

    def select(self, columns):
        self.columns = columns
        return self

    def eq(self, key, value):
        self.filters.append((key, value))
        return self

    def order(self, *args, **kwargs):
        return self

    def range(self, start, end):
        self.client.calls.append((self.table_name, self.columns, list(self.filters), start, end))
        return self

    def execute(self):
        return FakeResponse([])


class FakeBucket:
    def __init__(self):
        self.prefixes = []
        self.downloaded = []

    def list(self, prefix, options=None):
        self.prefixes.append((prefix, options))
        if prefix == "user-123/personal":
            return [{"name": "a" * 32 + "_rapport.pdf", "created_at": "2026-11-25T10:00:00Z"}]
        return []

    def download(self, path):
        self.downloaded.append(path)
        return b"%PDF-1.7\ncontenu"


class FakeClient:
    def __init__(self):
        self.calls = []
        self.storage = self
        self.bucket = FakeBucket()

    def from_(self, bucket_name):
        self.asserted_bucket = bucket_name
        return self.bucket

    def table(self, name):
        return FakeQuery(self, name)


class User:
    id = "user-123"
    email = "owner@example.test"


class PersonalDataExportTests(unittest.TestCase):
    def test_export_is_scoped_to_owner_and_workspace(self):
        client = FakeClient()
        result = build_personal_data_export(client, User(), "personal")

        self.assertEqual(result["workspace"], "personal")
        self.assertEqual(result["version"], 2)
        self.assertIn("financial_transactions_and_subscription_details", result["excluded"])
        self.assertEqual(result["profile"]["id"], "user-123")
        self.assertEqual(len(client.calls), 14)
        self.assertEqual(client.asserted_bucket, "sowia-files")
        self.assertEqual(len(result["data"]["private_documents"]), 1)
        pdf = result["data"]["private_documents"][0]
        self.assertEqual(pdf["name"], "rapport.pdf")
        self.assertEqual(base64.b64decode(pdf["content_base64"]), b"%PDF-1.7\ncontenu")
        self.assertEqual(client.bucket.downloaded, ["user-123/personal/" + "a" * 32 + "_rapport.pdf"])
        for table, columns, filters, start, end in client.calls:
            owner_filter = ("owner_id", "user-123") if table == "sowia_global_projects" else ("user_id", "user-123")
            self.assertIn(owner_filter, filters)
            if table not in {"sowia_user_preferences", "sowia_global_profiles", "sowia_global_projects"}:
                self.assertIn(("workspace_id", "personal"), filters)
            self.assertEqual(start, 0)
            self.assertEqual(end, 499)
        self.assertEqual(
            {call[0] for call in client.calls} - {
                "sowia_conversations", "sowia_messages", "sowia_memory_items",
                "sowia_projects", "sowia_agents", "sowia_agent_memory_items",
                "sowia_agent_conversations", "sowia_agent_messages",
                "sowia_growth_leads", "sowia_user_preferences",
            },
            {
                "sowia_global_profiles", "sowia_global_projects",
                "sowia_night_exchange_apps", "sowia_night_exchange_events",
            },
        )
        self.assertNotIn("sowia_paypal_webhook_events", {call[0] for call in client.calls})

    def test_rejects_missing_identity(self):
        with self.assertRaises(PermissionError):
            build_personal_data_export(FakeClient(), object())

    def test_rejects_unknown_workspace(self):
        with self.assertRaises(ValueError):
            build_personal_data_export(FakeClient(), User(), "global")

    def test_serializes_as_utf8_json(self):
        payload = serialize_personal_data_export({
            "label": "Mémoire SOW IA", "items": [{"content": "été"}]
        })
        decoded = json.loads(payload.decode("utf-8"))
        self.assertEqual(decoded["items"][0]["content"], "été")


    def test_export_stops_instead_of_truncating_at_storage_listing_limit(self):
        client = FakeClient()
        client.bucket.list = lambda prefix, options=None: [
            {"name": f"{index}.pdf"} for index in range(1000)
        ]
        with self.assertRaisesRegex(RuntimeError, "1 000 fichiers"):
            build_personal_data_export(client, User(), "personal")

    def test_export_rejects_storage_path_outside_authenticated_owner(self):
        from unittest.mock import patch
        from personal_data_export import _export_private_documents

        client = FakeClient()
        foreign = {
            "name": "document.pdf",
            "path": "user-999/personal/document.pdf",
        }
        with patch("personal_data_export._list_private_pdf_objects", return_value=[foreign]):
            with self.assertRaises(PermissionError):
                _export_private_documents(client, User(), "personal")
        self.assertEqual(client.bucket.downloaded, [])

    def test_export_rejects_non_pdf_storage_payload(self):
        from unittest.mock import patch
        from personal_data_export import _export_private_documents

        client = FakeClient()
        client.bucket.download = lambda path: b"not a PDF"
        owned = {
            "name": "rapport.pdf",
            "path": "user-123/personal/rapport.pdf",
        }
        with patch("personal_data_export._list_private_pdf_objects", return_value=[owned]):
            with self.assertRaisesRegex(RuntimeError, "pas un PDF lisible"):
                _export_private_documents(client, User(), "personal")


    def test_export_paginates_without_skipping_rows(self):
        from personal_data_export import _fetch_owned_rows

        class PageQuery:
            def __init__(self):
                self.bounds = None
                self.filters = []

            def select(self, columns):
                return self

            def eq(self, key, value):
                self.filters.append((key, value))
                return self

            def order(self, *args, **kwargs):
                return self

            def range(self, start, end):
                self.bounds = (start, end)
                requested_ranges.append(self.bounds)
                return self

            def execute(self):
                start, end = self.bounds
                count = 500 if start == 0 else 1
                return FakeResponse([{"row": start + index} for index in range(count)])

        class PageClient:
            def table(self, name):
                return PageQuery()

        requested_ranges = []
        rows = _fetch_owned_rows(
            PageClient(), "sowia_messages", "id, content",
            "user-123", "personal"
        )
        self.assertEqual(len(rows), 501)
        self.assertEqual(requested_ranges, [(0, 499), (500, 999)])


if __name__ == "__main__":
    unittest.main()
