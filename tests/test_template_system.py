import base64
import os
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from template_system.docx import generate_docx
from template_system.latex import generate_latex
from template_system.render import render_markdown
from template_system.theme import ThemeError, load_theme, resolve_theme
from template_system.xml_utils import NS, qn

PANDOC = os.environ.get("PANDOC") or shutil.which("pandoc")
PIXEL = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII="
)


class ThemeTests(unittest.TestCase):
    def test_default_theme_uses_24_point_atkinson(self):
        theme = load_theme()
        self.assertEqual(theme.base_font_pt, 24)
        self.assertEqual(theme.font_family, "Atkinson Hyperlegible")
        self.assertEqual(theme.content_width_in, 7.5)

    def test_font_size_boundaries_and_validation(self):
        for size in (14, 24, 42, "24", 24.0):
            self.assertEqual(resolve_theme(font_size=size).base_font_pt, int(size))
        for size in (13, 43, 24.5, True, "not-a-size"):
            with self.assertRaises(ThemeError):
                resolve_theme(font_size=size)
        with self.assertRaises(ThemeError):
            resolve_theme(font_family="Comic Sans MS")

    def test_latex_base_files_override_builtins(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            base_style = directory / "base.sty"
            base_template = directory / "base.tex"
            base_style.write_text("% custom base\n\\newcommand{\\LPBaseFontSize}{@@BASE_FONT@@}\n", encoding="utf-8")
            base_template.write_text("% custom template\n$body$\n", encoding="utf-8")
            with patch("template_system.latex.BASE_STY", base_style), patch("template_system.latex.BASE_TEX", base_template):
                style, template = generate_latex(
                    load_theme(), directory / "out.sty", directory / "out.tex"
                )
                style_text = style.read_text(encoding="utf-8")
                template_text = template.read_text(encoding="utf-8")
        self.assertIn("custom base", style_text)
        self.assertIn("24", style_text)
        self.assertIn("custom template", template_text)

    def test_latex_theme_values_are_editable_and_complete(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            style, template = generate_latex(
                resolve_theme(font_size=42),
                directory / "large-print.sty",
                directory / "large-print.tex",
            )
            style_text = style.read_text(encoding="utf-8")
            template_text = template.read_text(encoding="utf-8")
        self.assertIn("\\fontsize{42pt}{50pt}", style_text)
        self.assertIn("paperwidth=8.5in,paperheight=11.0in,margin=0.5in", style_text)
        self.assertIn("referencepink}{HTML}{F4A3D4}", style_text)
        self.assertIn("captionyellow}{HTML}{FFFF5B}", style_text)
        self.assertIn("\\pandocbounded", style_text)
        self.assertIn("\\tightlist", style_text)
        self.assertIn("\\fancyhead[L]{\\leftmark}", style_text)
        self.assertIn("\\fancyfoot[C]{\\thepage}", style_text)
        self.assertNotIn("@@", style_text)
        self.assertIn("$body$", template_text)


@unittest.skipUnless(PANDOC, "Pandoc is required for template integration tests")
class RenderTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="large-print-tests-")
        self.directory = Path(self.temporary.name)
        self.image = self.directory / "pixel.png"
        self.image.write_bytes(PIXEL)
        self.markdown = f"""# Chapter One

Text with *emphasis*.

| A | B |
|---|---|
| one | two |
| three | four |

![A useful description]({self.image})

$pg12
"""
        self.theme = load_theme()

    def tearDown(self):
        self.temporary.cleanup()

    def render(self, name, output_format, filters=()):
        destination = self.directory / name
        with patch.dict(os.environ, {"PANDOC": PANDOC}):
            render_markdown(self.markdown, output_format, destination, self.theme, filters)
        return destination

    def test_docx_xml_has_accessible_styles_and_running_content(self):
        output = self.render("output.docx", "docx")
        with ZipFile(output) as archive:
            styles = ET.fromstring(archive.read("word/styles.xml"))
            document = ET.fromstring(archive.read("word/document.xml"))
            header = archive.read("word/lp-header.xml").decode("utf-8")
            footer = archive.read("word/lp-footer.xml").decode("utf-8")
        print_styles = [
            style for style in styles.findall(".//w:style", NS)
            if style.get(qn("w", "styleId")) == "PrintPgNum"
        ]
        self.assertEqual(len(print_styles), 1)
        reference = print_styles[0]
        self.assertEqual(reference.get(qn("w", "customStyle")), "1")
        reference_properties = reference.find("w:pPr", NS)
        self.assertEqual(reference_properties.find("w:shd", NS).get(qn("w", "fill")), "F4A3D4")
        self.assertEqual(reference_properties.find("w:pBdr/w:wtop", NS).get(qn("w", "color")), "F4A3D4")
        self.assertEqual(len(reference_properties.findall("w:tabs/w:tab", NS)), 2)
        for shading in styles.findall(".//w:shd", NS) + document.findall(".//w:shd", NS):
            self.assertFalse(shading.get(qn("w", "fill")).startswith("#"))
        tables = document.findall(".//w:tbl", NS)
        self.assertEqual(len(tables), 1)
        self.assertEqual(tables[0].find("w:tblPr/w:tblW", NS).get(qn("w", "type")), "pct")
        self.assertEqual(tables[0].find("w:tblPr/w:tblW", NS).get(qn("w", "w")), "5000")
        fills = [cell.get(qn("w", "fill")) for cell in tables[0].findall(".//w:shd", NS)]
        self.assertIn("EAF2F8", fills)
        self.assertIn("FFFFFF", fills)
        captions = [
            paragraph for paragraph in document.findall(".//w:p", NS)
            if paragraph.find("w:pPr/w:pStyle", NS) is not None
            and paragraph.find("w:pPr/w:pStyle", NS).get(qn("w", "val")) == "ImageCaption"
        ]
        self.assertEqual(len(captions), 1)
        self.assertEqual(captions[0].find("w:pPr/w:shd", NS).get(qn("w", "fill")), "FFFF5B")
        for paragraph in document.findall(".//w:p", NS):
            if paragraph.find(".//w:drawing", NS) is not None:
                shading = paragraph.find("w:pPr/w:shd", NS)
                self.assertTrue(shading is None or shading.get(qn("w", "fill")) != "FFFF5B")
        self.assertIn("STYLEREF", header)
        self.assertIn("Heading 1", header)
        self.assertIn("PAGE", footer)
        section = document.find(".//w:sectPr", NS)
        self.assertEqual(section.find("w:pgSz", NS).get(qn("w", "w")), "12240")
        self.assertEqual(section.find("w:pgMar", NS).get(qn("w", "left")), "720")
        reference_paragraph = next(
            paragraph for paragraph in document.findall(".//w:p", NS)
            if paragraph.find("w:pPr/w:pStyle", NS) is not None
            and paragraph.find("w:pPr/w:pStyle", NS).get(qn("w", "val")) == "PrintPgNum"
        )
        self.assertIn("12\t12", "".join(reference_paragraph.itertext()))

    def test_odt_xml_has_striped_tables_caption_and_reference_page(self):
        output = self.render("output.odt", "odt")
        with ZipFile(output) as archive:
            styles = ET.fromstring(archive.read("styles.xml"))
            content = ET.fromstring(archive.read("content.xml"))
        reference = next(
            style for style in styles.findall(".//style:style", NS)
            if style.get(qn("style", "name")) == "Print_20_Pg_20_Num"
        )
        properties = reference.find("style:paragraph-properties", NS)
        self.assertEqual(properties.get(qn("fo", "background-color")), "#F4A3D4")
        self.assertEqual(properties.get(qn("fo", "border-top")), "2.24pt solid #F4A3D4")
        self.assertEqual(properties.get(qn("fo", "border-bottom")), "2.24pt solid #F4A3D4")
        self.assertEqual(len(properties.findall("style:tab-stops/style:tab-stop", NS)), 2)
        page = styles.find(".//style:page-layout-properties", NS)
        self.assertEqual(page.get(qn("fo", "page-width")), "8.5in")
        self.assertEqual(page.get(qn("fo", "margin-left")), "0.5in")
        table = content.find(".//table:table", NS)
        self.assertEqual(table.get(qn("table", "style-name")), "LpTable")
        fills = [cell.get(qn("fo", "background-color")) for cell in content.findall(".//style:table-cell-properties", NS)]
        self.assertIn("#EAF2F8", fills)
        self.assertIn("#FFFFFF", fills)
        caption = next(
            paragraph for paragraph in content.findall(".//text:p", NS)
            if paragraph.get(qn("text", "style-name")) == "LpCaption"
        )
        self.assertEqual("".join(caption.itertext()), "A useful description")
        for paragraph in content.findall(".//text:p", NS):
            if paragraph.find(".//draw:frame", NS) is not None:
                self.assertNotEqual(paragraph.get(qn("text", "style-name")), "LpCaption")
        reference_paragraph = next(
            paragraph for paragraph in content.findall(".//text:p", NS)
            if paragraph.get(qn("text", "style-name")) == "Print_20_Pg_20_Num"
        )
        self.assertEqual("".join(reference_paragraph.itertext()), "1212")
        self.assertIsNotNone(reference_paragraph.find("text:tab", NS))
        chapter = styles.find(".//style:master-page/style:header//text:chapter", NS)
        self.assertEqual(chapter.get(qn("text", "outline-level")), "1")
        self.assertIsNotNone(styles.find(".//style:master-page/style:footer//text:page-number", NS))

    def test_latex_uses_chapters_full_width_tables_and_reference_macro(self):
        output = self.render("output.tex", "latex")
        text = output.read_text(encoding="utf-8")
        self.assertIn("\\chapter{Chapter One}", text)
        self.assertNotIn("\\section{Chapter One}", text)
        self.assertIn("\\PrintReferencePage{12}", text)
        self.assertIn("\\pandocbounded", text)
        self.assertIn("\\real{0.5000}", text)
        self.assertIn("\\caption{A useful description}", text)

    def test_existing_page_number_filters_compose_with_template_filter(self):
        root = Path(__file__).resolve().parents[1]
        filters = (
            root / "pandoc/filters/lp-tag-reference-page-numbers.lua",
            root / "pandoc/filters/lp-format-tagged-page-numbers.lua",
        )
        output = self.render("filtered.tex", "latex", filters)
        self.assertIn("\\PrintReferencePage{12}", output.read_text(encoding="utf-8"))

    def test_docx_font_size_boundaries_reach_styles(self):
        for size, expected in ((14, "28"), (42, "84")):
            theme = resolve_theme(font_size=size)
            destination = self.directory / f"size-{size}.docx"
            with patch.dict(os.environ, {"PANDOC": PANDOC}):
                generate_docx(theme, destination)
            with ZipFile(destination) as archive:
                styles = ET.fromstring(archive.read("word/styles.xml"))
            normal = next(
                style for style in styles.findall(".//w:style", NS)
                if style.get(qn("w", "styleId")) == "Normal"
            )
            self.assertEqual(normal.find("w:rPr/w:sz", NS).get(qn("w", "val")), expected)


if __name__ == "__main__":
    unittest.main()
