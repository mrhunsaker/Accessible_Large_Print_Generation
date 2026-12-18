import unittest
from html.parser import HTMLParser
from pathlib import Path


STATIC = Path(__file__).resolve().parents[1] / "static"


class PageParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tags = []
        self.ids = set()
        self.labels_for = set()
        self.select_ids = set()
        self.radio_values = set()
        self.scripts = []

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        self.tags.append(tag)
        if "id" in attributes:
            self.ids.add(attributes["id"])
        if tag == "label" and "for" in attributes:
            self.labels_for.add(attributes["for"])
        if tag == "select" and "id" in attributes:
            self.select_ids.add(attributes["id"])
        if tag == "input" and attributes.get("type") == "radio":
            self.radio_values.add(attributes.get("value"))
        if tag == "script":
            self.scripts.append(attributes)


class StaticAccessibilityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = (STATIC / "index.html").read_text(encoding="utf-8")
        cls.parser = PageParser()
        cls.parser.feed(cls.html)

    def test_document_language_and_landmarks(self):
        self.assertIn('lang="en"', self.html)
        self.assertIn("main", self.parser.tags)
        self.assertIn("header", self.parser.tags)
        self.assertIn("footer", self.parser.tags)
        self.assertIn("Skip to main content", self.html)

    def test_seven_planned_dropdowns(self):
        self.assertEqual(
            self.parser.select_ids,
            {
                "pipeline-preset",
                "output-format",
                "translation",
                "list-mode",
                "fill-in-length",
                "theme",
                "reference-choice",
            },
        )

    def test_four_preview_modes_and_accessibility_options(self):
        self.assertEqual(self.parser.radio_values, {"html", "plain", "diff", "native"})
        for element_id in ["auto-run", "highlight-changes", "show-warnings", "reduce-motion"]:
            self.assertIn(element_id, self.parser.ids)
            self.assertIn(element_id, self.parser.labels_for)

    def test_preview_is_sandboxed_and_scripts_are_external(self):
        self.assertIn('sandbox=""', self.html)
        self.assertIn('aria-live="polite"', self.html)
        self.assertIn('role="alert"', self.html)
        for script in self.parser.scripts:
            self.assertIn("src", script)
            self.assertNotIn("integrity", script)

    def test_javascript_has_no_inline_evaluation(self):
        javascript = (STATIC / "app.js").read_text(encoding="utf-8")
        self.assertNotIn("eval(", javascript)
        self.assertNotIn("innerHTML", javascript)


if __name__ == "__main__":
    unittest.main()
