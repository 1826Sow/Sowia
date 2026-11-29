import unittest
from urllib.error import HTTPError, URLError
from unittest.mock import Mock

from sowia_service_health import SERVICE_ENDPOINTS, build_service_checks


class ServiceHealthTests(unittest.TestCase):
    def test_checks_only_fixed_public_endpoints_and_reads_one_byte(self):
        response = Mock()
        response.getcode.return_value = 200
        response.read.return_value = b"x"
        opener = Mock(return_value=response)

        rows = build_service_checks(opener=opener, timeout=2)

        self.assertEqual(len(rows), len(SERVICE_ENDPOINTS))
        self.assertTrue(all(row["État"] == "Accessible" for row in rows))
        self.assertEqual(
            [call.args[0].full_url for call in opener.call_args_list],
            [url for _, url in SERVICE_ENDPOINTS],
        )
        self.assertTrue(all(call.args[0].get_header("Range") == "bytes=0-0"
                            for call in opener.call_args_list))
        self.assertEqual(response.read.call_count, len(SERVICE_ENDPOINTS))
        self.assertTrue(all(call.args == (1,) for call in response.read.call_args_list))
        self.assertEqual(response.close.call_count, len(SERVICE_ENDPOINTS))

    def test_http_error_is_reported_without_crashing(self):
        def opener(request, timeout):
            raise HTTPError(request.full_url, 503, "Unavailable", {}, None)

        rows = build_service_checks(opener=opener)
        self.assertTrue(all(row["État"] == "À vérifier" for row in rows))
        self.assertTrue(all("HTTP 503" in row["Détail"] for row in rows))

    def test_network_error_is_reported_without_exposing_details(self):
        def opener(request, timeout):
            raise URLError(TimeoutError("private diagnostic detail"))

        rows = build_service_checks(opener=opener)
        self.assertTrue(all(row["État"] == "À vérifier" for row in rows))
        self.assertTrue(all("TimeoutError" in row["Détail"] for row in rows))
        self.assertTrue(all("private diagnostic detail" not in row["Détail"] for row in rows))

    def test_timeout_must_be_positive(self):
        with self.assertRaises(ValueError):
            build_service_checks(timeout=0)


if __name__ == "__main__":
    unittest.main()
