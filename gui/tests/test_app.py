import os
import shutil
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient
from nicegui import app as nicegui_app

import gui.app as gui_app
from gui import core


class ValidationTests(unittest.TestCase):
    def test_registry_has_fourteen_unique_filters(self):
        self.assertEqual(len(core.FILTERS), 14)
        self.assertEqual(len(core.FILTER_BY_ID), 14)
        for filter_item in core.FILTERS:
            self.assertTrue((core.ROOT / filter_item["path"]).is_file())

    def test_filter_ids_are_sorted_in_registry_order(self):
        ids = ["lp-tag-reference-page-numbers", "lp-fix-common-file-errors"]
        self.assertEqual(
            core.normalize_filter_ids(ids),
            ["lp-fix-common-file-errors", "lp-tag-reference-page-numbers"],
        )

    def test_unknown_filter_is_rejected(self):
        with self.assertRaises(core.RequestError):
            core.normalize_filter_ids(["not-a-filter"])

    def test_options_are_validated(self):
        options = core.normalize_options({"translation": "ebae", "fill_in_length": "12"})
        self.assertEqual(options["translation"], "EBAE")
        self.assertEqual(options["fill_in_length"], 12)
        for value in ({"fill_in_length": 22}, {"list_mode": "unknown"}, {"fill_in_length": 1.5}):
            with self.assertRaises(core.RequestError):
                core.normalize_options(value)

    def test_diff_preview_uses_plain_backend_output(self):
        self.assertEqual(core.normalize_preview("diff"), "plain")

    def test_template_options_are_validated(self):
        info = core.template_info()
        self.assertEqual(info["font_size"], 24)
        normalized = core.normalize_template({"font_size": "30", "font_family": "Verdana"})
        self.assertEqual(normalized["font_size"], 30)
        self.assertEqual(normalized["font_family"], "Verdana")
        for value in ({"font_size": 13}, {"font_size": 43}, {"font_family": "Unknown"}, {"enabled": "yes"}):
            with self.assertRaises(core.RequestError):
                core.normalize_template(value)

    def test_non_loopback_server_is_rejected(self):
        for host in ("0.0.0.0", "192.168.1.4", "example.com"):
            with self.assertRaises(ValueError):
                gui_app.validate_loopback_host(host)
        self.assertEqual(gui_app.validate_loopback_host("127.0.0.1"), "127.0.0.1")
        self.assertEqual(gui_app.validate_loopback_host("::1"), "::1")


class TransformationTests(unittest.TestCase):
    def test_transform_returns_preview_diff_and_impact(self):
        def fake_invoke(input_path, output_path, output_format, filter_ids, options, reference_path=None):
            text = input_path.read_text(encoding="utf-8")
            if filter_ids:
                text += "\nfiltered"
            output_path.write_text(text, encoding="utf-8")

        with patch.object(core, "invoke_pandoc", fake_invoke):
            result = core.transform_document(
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
        with self.assertRaises(core.RequestError):
            core.download_document({"markdown": "hello", "format": "pdf"})

    def test_latex_download_uses_template_renderer_and_options(self):
        def fake_render(source, destination, output_format, theme, filter_paths, extra_environment=None):
            self.assertEqual(output_format, "latex")
            self.assertEqual(theme.base_font_pt, 30)
            self.assertEqual(extra_environment["LP_TRANSLATION"], "EBAE")
            destination.write_bytes(b"latex-output")

        with patch.object(core, "render_file", fake_render):
            data, filename, content_type = core.download_document(
                {
                    "markdown": "hello",
                    "format": "latex",
                    "options": {"translation": "EBAE"},
                    "template": {"font_size": 30, "font_family": "Verdana"},
                }
            )
        self.assertEqual(data, b"latex-output")
        self.assertEqual(filename, "large-print-output.tex")
        self.assertIn("x-tex", content_type)

    def test_utility_action_is_allowlisted(self):
        for action in ("not-allowed", [], None):
            with self.assertRaises(core.RequestError):
                core.run_utility({"action": action})

    def test_reference_upload_is_validated(self):
        with self.assertRaises(core.RequestError):
            core.write_reference(Path("/tmp"), {"name": "reference.pdf", "data_base64": "AA=="})
        with self.assertRaises(core.RequestError):
            core.write_reference(Path("/tmp"), {"name": "reference.odt", "data_base64": "not base64"})


class NiceGuiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        nicegui_app.config.add_run_config(
            reload=False,
            title="Large Print Studio",
            viewport="width=device-width, initial-scale=1",
            favicon=None,
            dark=False,
            language="en-US",
            binding_refresh_interval=0.1,
            reconnect_timeout=3.0,
            message_history_length=1000,
            tailwind=True,
            unocss=None,
            prod_js=True,
            show_welcome_message=False,
            markdown=False,
        )
        cls.client = TestClient(nicegui_app)

    def request(self, method, path, payload=None, headers=None):
        request_headers = {"host": "127.0.0.1:8765"}
        if headers:
            request_headers.update(headers)
        return self.client.request(method, path, json=payload, headers=request_headers)

    def test_health_and_security_headers(self):
        response = self.request("GET", "/api/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "ok")
        self.assertEqual(response.headers["X-Content-Type-Options"], "nosniff")
        self.assertIn("default-src 'self'", response.headers["Content-Security-Policy"])
        self.assertEqual(response.headers["Cache-Control"], "no-store")

    def test_filter_registry_endpoint(self):
        response = self.request("GET", "/api/filters")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json()["filters"]), 14)
        self.assertIn("large-print", response.json()["presets"])
        self.assertEqual(response.json()["template"]["font_size"], 24)
        self.assertIn("Atkinson Hyperlegible", response.json()["template"]["font_families"])

    def test_index_has_language_landmarks_and_accessible_controls(self):
        response = self.request("GET", "/")
        self.assertEqual(response.status_code, 200)
        body = response.text
        self.assertIn('<html lang="en-US">', body)
        self.assertIn('"tag":"header"', body)
        self.assertIn('"tag":"main"', body)
        self.assertIn('"tag":"footer"', body)
        self.assertIn('"role":"tablist"', body)
        self.assertIn('"role":"tabpanel"', body)
        self.assertIn("Skip to main content", body)
        self.assertIn("sandbox", body)
        self.assertIn("aria-live", body)
        self.assertIn("Catppuccin", body)

    def test_transform_endpoint_returns_validation_errors(self):
        response = self.request("POST", "/api/transform", {"markdown": "hello", "filters": ["unknown"]})
        self.assertEqual(response.status_code, 400)
        self.assertIn("unknown filter", response.json()["error"])

    def test_transform_endpoint_uses_core_pipeline(self):
        def fake_invoke(input_path, output_path, output_format, filter_ids, options, reference_path=None):
            output_path.write_text(input_path.read_text(encoding="utf-8"), encoding="utf-8")

        with patch.object(core, "invoke_pandoc", fake_invoke):
            response = self.request("POST", "/api/transform", {"markdown": "hello", "filters": []})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["plain"], "hello")

    def test_download_endpoint_returns_attachment(self):
        with patch.object(core, "download_document", return_value=(b"document", "large-print-output.html", "text/html")):
            response = self.request("POST", "/api/download", {"markdown": "hello"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content, b"document")
        self.assertIn("attachment", response.headers["Content-Disposition"])

    def test_cross_origin_post_is_rejected(self):
        response = self.request(
            "POST",
            "/api/transform",
            {"markdown": "hello"},
            headers={"origin": "https://example.com"},
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("cross-origin", response.json()["error"])
        self.assertEqual(response.headers["X-Content-Type-Options"], "nosniff")

    def test_oversized_request_is_rejected(self):
        response = self.client.post(
            "/api/transform",
            content=b"{}",
            headers={"host": "127.0.0.1:8765", "content-length": str(core.MAX_REQUEST_BYTES + 1)},
        )
        self.assertEqual(response.status_code, 413)
        self.assertIn("12 MiB", response.json()["error"])

    def test_latte_stylesheet_contains_accessible_theme_rules(self):
        stylesheet = (Path(core.ROOT) / "gui" / "latte.css").read_text(encoding="utf-8")
        for color in ("#eff1f5", "#4c4f69", "#1e66f5", "#8839ef"):
            self.assertIn(color, stylesheet)
        self.assertIn(":focus-visible", stylesheet)
        self.assertIn("prefers-reduced-motion", stylesheet)
        self.assertIn(".lp-skip-link", stylesheet)


PANDOC = os.environ.get("PANDOC") or shutil.which("pandoc")


@unittest.skipUnless(PANDOC, "Pandoc is required for integration tests")
class PandocIntegrationTests(unittest.TestCase):
    def test_real_transform_and_utility(self):
        with patch.dict(os.environ, {"PANDOC": PANDOC}):
            result = core.transform_document(
                {
                    "markdown": "This   has a triple---dash.\n\n12\n",
                    "filters": ["lp-fix-common-file-errors", "lp-tag-reference-page-numbers"],
                    "include_impact": False,
                }
            )
            self.assertIn("triple-dash", result["plain"])
            self.assertIn("$pg12", result["plain"])
            utility = core.run_utility({"action": "dn_text_cleanup", "input": "first\nsecond\n\nnext"})
            self.assertEqual(utility, "first second\n\nnext")

    def test_real_odt_download(self):
        with patch.dict(os.environ, {"PANDOC": PANDOC}):
            data, filename, content_type = core.download_document(
                {"markdown": "# Heading\n", "format": "odt", "filters": []}
            )
        self.assertTrue(data.startswith(b"PK"))
        self.assertEqual(filename, "large-print-output.odt")
        self.assertIn("opendocument", content_type)

    def test_real_latex_download(self):
        with patch.dict(os.environ, {"PANDOC": PANDOC}):
            data, filename, content_type = core.download_document(
                {"markdown": "# Heading\n\n$pg12\n", "format": "latex", "filters": []}
            )
        self.assertIn(b"\\chapter{Heading}", data)
        self.assertIn(b"\\PrintReferencePage{12}", data)
        self.assertEqual(filename, "large-print-output.tex")
        self.assertIn("x-tex", content_type)


if __name__ == "__main__":
    unittest.main()
