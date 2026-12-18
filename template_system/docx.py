from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from template_system.theme import Theme, inches_to_twips, points_to_half_points, points_to_twips
from template_system.xml_utils import NS, child, qn, read_xml, rewrite_zip, set_attributes, xml_bytes

TEMPLATE_DIR = Path(__file__).resolve().parents[1] / "templates"
BASE_DOCX = TEMPLATE_DIR / "docx" / "base.docx"
GENERATED_DOCX = TEMPLATE_DIR / "docx" / "LargePrint-reference.docx"
W_REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"


def _pandoc() -> str:
    executable = os.environ.get("PANDOC") or shutil.which("pandoc")
    if not executable:
        raise RuntimeError("Pandoc is required to create a DOCX base document")
    return executable


def _style(root: ET.Element, style_id: str, kind: str = "paragraph") -> ET.Element:
    for element in root.findall(".//w:style", NS):
        if element.get(qn("w", "styleId")) == style_id:
            return element
    element = ET.SubElement(root, qn("w", "style"), {
        qn("w", "type"): kind,
        qn("w", "styleId"): style_id,
    })
    ET.SubElement(element, qn("w", "name"), {qn("w", "val"): style_id})
    return element


def _run_properties(style: ET.Element) -> ET.Element:
    return child(style, qn("w", "rPr"))


def _font(properties: ET.Element, theme: Theme, size: int, bold: bool = False) -> None:
    fonts = child(properties, qn("w", "rFonts"))
    set_attributes(fonts, {
        qn("w", "ascii"): theme.font_family,
        qn("w", "hAnsi"): theme.font_family,
        qn("w", "eastAsia"): theme.font_family,
        qn("w", "cs"): theme.font_family,
        qn("w", "asciiTheme"): None,
        qn("w", "hAnsiTheme"): None,
        qn("w", "eastAsiaTheme"): None,
        qn("w", "cstheme"): None,
    })
    set_attributes(child(properties, qn("w", "sz")), {qn("w", "val"): str(points_to_half_points(size))})
    set_attributes(child(properties, qn("w", "szCs")), {qn("w", "val"): str(points_to_half_points(size))})
    color = child(properties, qn("w", "color"))
    set_attributes(color, {
        qn("w", "val"): theme.colors["text"].lstrip("#"),
        qn("w", "themeColor"): None,
        qn("w", "themeShade"): None,
        qn("w", "themeTint"): None,
    })
    for tag in ("b", "bCs"):
        element = properties.find(qn("w", tag))
        if bold:
            child(properties, qn("w", tag))
        elif element is not None:
            properties.remove(element)


def _paragraph_properties(style: ET.Element) -> ET.Element:
    return child(style, qn("w", "pPr"))


def _shading(properties: ET.Element, color: str) -> None:
    set_attributes(child(properties, qn("w", "shd")), {
        qn("w", "val"): "clear",
        qn("w", "color"): "auto",
        qn("w", "fill"): color.lstrip("#"),
    })


def _borders(properties: ET.Element, color: str) -> None:
    borders = child(properties, qn("w", "pBdr"))
    for edge in ("top", "bottom"):
        set_attributes(child(borders, qn("w", "w" + edge)), {
            qn("w", "val"): "single",
            qn("w", "sz"): "18",
            qn("w", "space"): "1",
            qn("w", "color"): color.lstrip("#"),
        })


def update_styles(root: ET.Element, theme: Theme) -> None:
    defaults = root.find("w:docDefaults/w:rPrDefault/w:rPr", NS)
    if defaults is not None:
        _font(defaults, theme, theme.base_font_pt)
    for style_id, role, bold in (
        ("Normal", "body", False),
        ("BodyText", "body", False),
        ("Heading1", "heading1", True),
        ("Heading2", "heading2", True),
        ("Heading3", "heading3", True),
        ("Caption", "caption", False),
    ):
        style = _style(root, style_id)
        _font(_run_properties(style), theme, theme.font_size(role), bold)
        properties = _paragraph_properties(style)
        set_attributes(child(properties, qn("w", "spacing")), {qn("w", "after"): "120"})
        if style_id == "Caption":
            _shading(properties, theme.colors["caption_yellow"])
    reference = _style(root, "PrintPgNum")
    reference.set(qn("w", "customStyle"), "1")
    set_attributes(child(reference, qn("w", "name")), {qn("w", "val"): "Print Pg Num"})
    set_attributes(child(reference, qn("w", "basedOn")), {qn("w", "val"): "BodyText"})
    _font(_run_properties(reference), theme, theme.font_size("reference_page"))
    properties = _paragraph_properties(reference)
    _shading(properties, theme.colors["reference_pink"])
    _borders(properties, theme.colors["reference_pink"])
    tabs = child(properties, qn("w", "tabs"))
    for tab in list(tabs):
        tabs.remove(tab)
    for position, kind in ((0, "left"), (points_to_twips(theme.content_width_in * 72), "right")):
        ET.SubElement(tabs, qn("w", "tab"), {
            qn("w", "val"): kind,
            qn("w", "pos"): str(position),
        })
    table = _style(root, "Table", "table")
    table_properties = child(table, qn("w", "tblPr"))
    set_attributes(child(table_properties, qn("w", "tblW")), {
        qn("w", "type"): "pct",
        qn("w", "w"): "5000",
    })
    child(table_properties, qn("w", "tblLayout")).set(qn("w", "type"), "fixed")


def _set_page_geometry(document: ET.Element, theme: Theme) -> None:
    for section in document.findall(".//w:sectPr", NS):
        set_attributes(child(section, qn("w", "pgSz")), {
            qn("w", "w"): str(inches_to_twips(theme.page_width_in)),
            qn("w", "h"): str(inches_to_twips(theme.page_height_in)),
        })
        set_attributes(child(section, qn("w", "pgMar")), {
            qn("w", "top"): str(inches_to_twips(theme.margin_in)),
            qn("w", "right"): str(inches_to_twips(theme.margin_in)),
            qn("w", "bottom"): str(inches_to_twips(theme.margin_in)),
            qn("w", "left"): str(inches_to_twips(theme.margin_in)),
            qn("w", "header"): str(inches_to_twips(theme.margin_in / 2)),
            qn("w", "footer"): str(inches_to_twips(theme.margin_in / 2)),
            qn("w", "gutter"): "0",
        })


def _field(paragraph: ET.Element, instruction: str, placeholder: str) -> None:
    field = ET.SubElement(paragraph, qn("w", "fldSimple"), {qn("w", "instr"): instruction})
    run = ET.SubElement(field, qn("w", "r"))
    ET.SubElement(run, qn("w", "t")).text = placeholder


def _header_xml() -> bytes:
    root = ET.Element(qn("w", "hdr"))
    paragraph = ET.SubElement(root, qn("w", "p"))
    _field(paragraph, ' STYLEREF "Heading 1" ', "Chapter")
    return xml_bytes(root)


def _footer_xml() -> bytes:
    root = ET.Element(qn("w", "ftr"))
    paragraph = ET.SubElement(root, qn("w", "p"))
    _field(paragraph, " PAGE ", "1")
    return xml_bytes(root)


def _ensure_running_content(document: ET.Element, relationships: ET.Element, content_types: ET.Element) -> dict[str, bytes]:
    sections = document.findall(".//w:sectPr", NS)
    if not sections:
        return {}
    header_id = "rIdLpHeader"
    footer_id = "rIdLpFooter"
    targets = {"lp-header.xml", "lp-footer.xml"}
    for relationship in list(relationships):
        if relationship.get(qn("pr", "Id")) in {header_id, footer_id} or relationship.get(qn("pr", "Target")) in targets:
            relationships.remove(relationship)
    for override in list(content_types):
        if override.get(qn("ct", "PartName")) in {"/word/lp-header.xml", "/word/lp-footer.xml"}:
            content_types.remove(override)
    for section in sections:
        for tag in ("headerReference", "footerReference"):
            for element in list(section.findall(qn("w", tag))):
                section.remove(element)
        section.insert(0, ET.Element(qn("w", "footerReference"), {
            qn("w", "type"): "default",
            qn("r", "id"): footer_id,
        }))
        section.insert(0, ET.Element(qn("w", "headerReference"), {
            qn("w", "type"): "default",
            qn("r", "id"): header_id,
        }))
    for relationship_id, kind, target in (
        (header_id, "header", "lp-header.xml"),
        (footer_id, "footer", "lp-footer.xml"),
    ):
        ET.SubElement(relationships, qn("pr", "Relationship"), {
            qn("pr", "Id"): relationship_id,
            qn("pr", "Type"): f"{W_REL}/{kind}",
            qn("pr", "Target"): target,
        })
        ET.SubElement(content_types, qn("ct", "Override"), {
            qn("ct", "PartName"): "/word/" + target,
            qn("ct", "ContentType"): f"application/vnd.openxmlformats-officedocument.wordprocessingml.{kind}+xml",
        })
    return {
        "word/lp-header.xml": _header_xml(),
        "word/lp-footer.xml": _footer_xml(),
    }


def _format_tables(document: ET.Element, theme: Theme) -> None:
    width = inches_to_twips(theme.content_width_in)
    for table in document.findall(".//w:tbl", NS):
        properties = child(table, qn("w", "tblPr"))
        table_style = properties.find(qn("w", "tblStyle"))
        if table_style is not None and table_style.get(qn("w", "val")) == "FigureTable":
            continue
        set_attributes(child(properties, qn("w", "tblW")), {
            qn("w", "type"): "pct",
            qn("w", "w"): "5000",
        })
        child(properties, qn("w", "tblLayout")).set(qn("w", "type"), "fixed")
        rows = table.findall("w:tr", NS)
        columns = table.findall("w:tblGrid/w:gridCol", NS)
        column_width = width // max(1, len(columns))
        for column in columns:
            column.set(qn("w", "w"), str(column_width))
        for row_index, row in enumerate(rows):
            if row_index == 0:
                row_properties = child(row, qn("w", "trPr"))
                child(row_properties, qn("w", "tblHeader"))
            fill = "D9EAF7" if row_index == 0 else (theme.colors["table_stripe"] if row_index % 2 else "FFFFFF")
            for cell in row.findall("w:tc", NS):
                cell_properties = child(cell, qn("w", "tcPr"))
                _shading(cell_properties, fill)
                set_attributes(child(cell_properties, qn("w", "tcW")), {
                    qn("w", "type"): "dxa",
                    qn("w", "w"): str(column_width),
                })
    for paragraph in document.findall(".//w:p", NS):
        style = paragraph.find("w:pPr/w:pStyle", NS)
        if style is not None and style.get(qn("w", "val")) in {"Caption", "ImageCaption", "FigureCaption"}:
            _shading(child(paragraph, qn("w", "pPr")), theme.colors["caption_yellow"])


def _format_docx(source: Path, destination: Path, theme: Theme) -> Path:
    destination.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(source) as archive:
        styles = read_xml(archive, "word/styles.xml")
        document = read_xml(archive, "word/document.xml")
        relationships = read_xml(archive, "word/_rels/document.xml.rels")
        content_types = read_xml(archive, "[Content_Types].xml")
    update_styles(styles, theme)
    _set_page_geometry(document, theme)
    _format_tables(document, theme)
    additions = _ensure_running_content(document, relationships, content_types)
    replacements = {
        "word/styles.xml": xml_bytes(styles),
        "word/document.xml": xml_bytes(document),
        "word/_rels/document.xml.rels": xml_bytes(relationships),
        "[Content_Types].xml": xml_bytes(content_types),
    }
    replacements.update(additions)
    temporary = destination.with_suffix(destination.suffix + ".tmp")
    rewrite_zip(source, temporary, replacements, additions)
    temporary.replace(destination)
    return destination


def _make_base(directory: Path) -> Path:
    for candidate in (BASE_DOCX, GENERATED_DOCX):
        if candidate.is_file():
            return candidate
    base = directory / "base.docx"
    source = directory / "base.md"
    source.write_text("# Reference\n", encoding="utf-8")
    result = subprocess.run(
        [_pandoc(), str(source), "--from=markdown", "--to=docx", "--output=" + str(base)],
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or "could not create DOCX base")
    return base


def generate_docx(theme: Theme, destination: Path) -> Path:
    with tempfile.TemporaryDirectory(prefix="large-print-docx-") as temporary:
        base = _make_base(Path(temporary))
        return _format_docx(base, destination, theme)


def format_docx_document(path: Path, theme: Theme) -> Path:
    temporary = path.with_suffix(path.suffix + ".tmp")
    _format_docx(path, temporary, theme)
    temporary.replace(path)
    return path
