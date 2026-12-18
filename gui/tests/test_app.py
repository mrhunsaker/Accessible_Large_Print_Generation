import json
import os
import shutil
import threading
import unittest
import urllib.error
import urllib.request
from unittest.mock import patch

import gui.app as app


class ValidationTests(unittest.TestCase):
    def test_registry_has_fourteen_unique_filters(self):
        self.assertEqual(len(app.FILTERS), 14)
        self.assertEqual(len(app.FILTER_BY_ID), 14)
        for filter_item in app.FILTERS:
            self.assertTrue((app.ROOT / filter_item["path"]).is_file())

    def test_filter_ids_are_sorted_in_registry_order(self):
        ids = ["lp-tag-reference-page-numbers", "lp-fix-common-file-errors"]
        self.assertEqual(
            app.normalize_filter_ids(ids),
            ["lp-fix-common-file-errors", "lp-tag-reference-page-numbers"],
        )

    def test_unknown_filter_is_rejected(self):
        with self.assertRaises(app.RequestError):
            app.normalize_filter_ids(["not-a-filter"])

    def test_options_are_validated(self):
        options = app.normalize_options({"translation": "ebae", "fill_in_length": "12"})
        self.assertEqual(options["translation"], "EBAE")
        self.assertEqual(options["fill_in_length"], 12)
        with self.assertRaises(app.RequestError):
            app.normalize_options({"fill_in_length": 22})
        with self.assertRaises(app.RequestError):
            app.normalize_options({"list_mode": "unknown"})
        with self.assertRaises(app.RequestError):
            app.normalize_options({"fill_in_length": 1.5})

    def test_diff_preview_uses_plain_backend_output(self):
        self.assertEqual(app.normalize_preview("diff"), "plain")

    def test_non_loopback_server_is_rejected(self):
        with self.assertRaises(ValueError):
            app.make_server("0.0.0.0", 0)


class TransformationTests(unittest.TestCase):
    def test_transform_returns_preview_diff_and_impact(self):
        def fake_invoke(input_path, output_path, output_format, filter_ids, options, reference_path=None):
            text = input_path.read_text(encoding="utf-8")
            if filter_ids:
                text += "\nfiltered"
            output_path.write_text(text, encoding="utf-8")

        with patch.object(app, "invoke_pandoc", fake_invoke):
            result = app.transform_document(
                {
                    "markdown": "hello",
                    "filters": ["lp-fix-common-file-errors"],
                    "preview": "html",
                }
            )
        self.assertIn("filtered", result["plain"])
        self.assertIn("diff", result)
        self.assertEqual(len(result["filter_results"]), 1)
        self.assertTrue(result["filter_results"][0]["changed"])

    def test_download_validates_format(self):
        with self.assertRaises(app.RequestError):
            app.download_document({"markdown": "hello", "format": "pdf"})

    def test_utility_action_is_allowlisted(self):
        with self.assertRaises(app.RequestError):
            app.run_utility({"action": "not-allowed"})


class HttpTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = app.make_server("127.0.0.1", 0)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base_url = f"http://127.0.0.1:{cls.server.server_address[1]}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.thread.join(timeout=5)
        cls.server.server_close()

    def request(self, path, payload=None):
        data = None if payload is None else json.dumps(payload).encode("utf-8")
        request = urllib.request.Request(
            self.base_url + path,
            data=data,
            headers={"Content-Type": "application/json"} if data else {},
        )
        return urllib.request.urlopen(request, timeout=5)

    def test_health_and_security_headers(self):
        with self.request("/api/health") as response:
            self.assertEqual(response.status, 200)
            self.assertEqual(json.loads(response.read())["status"], "ok")
            self.assertEqual(response.headers["X-Content-Type-Options"], "nosniff")
            self.assertIn("default-src 'self'", response.headers["Content-Security-Policy"])

    def test_index_is_served(self):
        with self.request("/") as response:
            body = response.read().decode("utf-8")
            self.assertIn("Large Print Studio", body)
            self.assertIn('role="tablist"', body)

    def test_unknown_filter_returns_json_error(self):
        with self.assertRaises(urllib.error.HTTPError) as context:
            self.request("/api/transform", {"markdown": "hello", "filters": ["unknown"]})
        self.assertEqual(context.exception.code, 400)
        self.assertIn("unknown filter", context.exception.read().decode("utf-8"))

    def test_cross_origin_post_is_rejected(self):
        request = urllib.request.Request(
            self.base_url + "/api/transform",
            data=json.dumps({"markdown": "hello"}).encode("utf-8"),
            headers={"Content-Type": "application/json", "Origin": "https://example.com"},
        )
        with self.assertRaises(urllib.error.HTTPError) as context:
            urllib.request.urlopen(request, timeout=5)
        self.assertEqual(context.exception.code, 400)


PANDOC = os.environ.get("PANDOC") or shutil.which("pandoc")


@unittest.skipUnless(PANDOC, "Pandoc is required for integration tests")
class PandocIntegrationTests(unittest.TestCase):
    def test_real_transform_and_utility(self):
        with patch.dict(os.environ, {"PANDOC": PANDOC}):
            result = app.transform_document(
                {
                    "markdown": "This   has a triple---dash.\n\n12\n",
                    "filters": ["lp-fix-common-file-errors", "lp-tag-reference-page-numbers"],
                    "include_impact": False,
                }
            )
            self.assertIn("triple-dash", result["plain"])
            self.assertIn("$pg12", result["plain"])
            utility = app.run_utility(
                {"action": "dn_text_cleanup", "input": "first\nsecond\n\nnext"}
            )
            self.assertEqual(utility, "first second\n\nnext")

    def test_real_odt_download(self):
        with patch.dict(os.environ, {"PANDOC": PANDOC}):
            data, filename, content_type = app.download_document(
                {"markdown": "# Heading\n", "format": "odt", "filters": []}
            )
        self.assertTrue(data.startswith(b"PK"))
        self.assertEqual(filename, "large-print-output.odt")
        self.assertIn("opendocument", content_type)


if __name__ == "__main__":
    unittest.main()
