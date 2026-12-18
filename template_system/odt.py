from __future__ import annotations

from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from template_system.theme import Theme
from template_system.xml_utils import NS, child, qn, read_xml, rewrite_zip, set_attributes, xml_bytes

TEMPLATE_DIR = Path(__file__).resolve().parents[1] / "templates"
REFERENCE_ODT = Path(__file__).resolve().parents[1] / "reference-doc" / "LargePrintTemplate-reference.odt"
BASE_ODT = TEMPLATE_DIR / "odt" / "base.odt"
GENERATED_ODT = TEMPLATE_DIR / "odt" / "LargePrint-reference.odt"


def _style(root: ET.Element, name: str, family: str = "paragraph") -> ET.Element:
    for element in root.findall(".//style:style", NS):
        if element.get(qn("style", "name")) == name and element.get(qn("style", "family")) == family:
            return element
    styles = root.find(qn("office", "styles"))
    if styles is None:
        styles = ET.Element(qn("office", "styles"))
        root.insert(0, styles)
    element = ET.SubElement(styles, qn("style", "style"), {
        qn("style", "name"): name,
        qn("style", "family"): family,
    })
    return element


def _properties(style: ET.Element, name: str) -> ET.Element:
    return child(style, qn("style", name))


def _font(properties: ET.Element, theme: Theme, size: int, bold: bool | None = None) -> None:
    weight = "bold" if bold else "normal"
    set_attributes(properties, {
        qn("style", "font-name"): theme.font_family,
        qn("style", "font-name-asian"): theme.font_family,
        qn("style", "font-name-complex"): theme.font_family,
        qn("fo", "font-size"): f"{size}pt",
        qn("style", "font-size-asian"): f"{size}pt",
        qn("style", "font-size-complex"): f"{size}pt",
        qn("fo", "font-weight"): weight,
        qn("style", "font-weight-asian"): weight,
        qn("style", "font-weight-complex"): weight,
        qn("fo", "font-style"): "normal",
        qn("style", "font-style-asian"): "normal",
        qn("style", "font-style-complex"): "normal",
        qn("fo", "color"): theme.colors["text"],
        qn("style", "use-window-font-color"): "false",
    })


def _paragraph(properties: ET.Element, theme: Theme, background: str | None = None, border: bool = False) -> None:
    border_value = f"2.24pt solid {theme.colors['reference_pink']}" if border else None
    set_attributes(properties, {
        qn("fo", "margin-top"): "0in",
        qn("fo", "margin-bottom"): "0.12in",
        qn("fo", "line-height"): "150%",
        qn("fo", "background-color"): background,
        qn("fo", "border"): None,
        qn("fo", "border-top"): border_value,
        qn("fo", "border-bottom"): border_value,
        qn("fo", "border-left"): "none" if border else None,
        qn("fo", "border-right"): "none" if border else None,
        qn("style", "keep-with-next"): "always" if border else None,
    })


def _set_page_geometry(root: ET.Element, theme: Theme) -> None:
    for properties in root.findall(".//style:page-layout-properties", NS):
        set_attributes(properties, {
            qn("fo", "page-width"): f"{theme.page_width_in}in",
            qn("fo", "page-height"): f"{theme.page_height_in}in",
            qn("fo", "margin-top"): f"{theme.margin_in}in",
            qn("fo", "margin-bottom"): f"{theme.margin_in}in",
            qn("fo", "margin-left"): f"{theme.margin_in}in",
            qn("fo", "margin-right"): f"{theme.margin_in}in",
        })


def _default_styles(root: ET.Element, theme: Theme) -> None:
    for element in root.findall(".//style:default-style", NS):
        family = element.get(qn("style", "family"))
        if family in {"paragraph", "text"}:
            _font(_properties(element, "text-properties"), theme, theme.base_font_pt)


def update_styles(root: ET.Element, theme: Theme) -> None:
    _set_page_geometry(root, theme)
    _default_styles(root, theme)
    standard = _style(root, "Standard")
    _font(_properties(standard, "text-properties"), theme, theme.base_font_pt)
    _paragraph(_properties(standard, "paragraph-properties"), theme)
    for name, role in (("Heading_20_1", "heading1"), ("Heading_20_2", "heading2"), ("Heading_20_3", "heading3")):
        style = _style(root, name)
        _font(_properties(style, "text-properties"), theme, theme.font_size(role), bold=True)
        _paragraph(_properties(style, "paragraph-properties"), theme)
        char_style = _style(root, name + "_20_Char", "text")
        _font(_properties(char_style, "text-properties"), theme, theme.font_size(role), bold=True)
    caption = _style(root, "Caption")
    _font(_properties(caption, "text-properties"), theme, theme.font_size("caption"))
    _paragraph(_properties(caption, "paragraph-properties"), theme, theme.colors["caption_yellow"])
    reference = _style(root, "Print_20_Pg_20_Num")
    _font(_properties(reference, "text-properties"), theme, theme.font_size("reference_page"))
    reference_paragraph = _properties(reference, "paragraph-properties")
    _paragraph(reference_paragraph, theme, theme.colors["reference_pink"], border=True)
    reference_graphic = _properties(reference, "graphic-properties")
    set_attributes(reference_graphic, {
        qn("draw", "fill"): "solid",
        qn("draw", "fill-color"): theme.colors["reference_pink"],
    })
    tab_stops = child(reference_paragraph, qn("style", "tab-stops"))
    for tab in list(tab_stops):
        tab_stops.remove(tab)
    for position, kind in (("0in", "left"), (f"{theme.content_width_in}in", "right")):
        ET.SubElement(tab_stops, qn("style", "tab-stop"), {
            qn("style", "position"): position,
            qn("style", "type"): kind,
        })
    for element in root.findall(".//style:default-style", NS):
        if element.get(qn("style", "family")) == "table":
            table_properties = _properties(element, "table-properties")
            set_attributes(table_properties, {
                qn("style", "width"): "100%",
                qn("table", "align"): "margins",
            })


def _set_running_content(root: ET.Element) -> None:
    masters = root.findall(".//style:master-page", NS)
    for master in masters:
        for tag in ("header", "footer"):
            for element in list(master.findall(qn("style", tag))):
                master.remove(element)
        header = ET.SubElement(master, qn("style", "header"))
        header_paragraph = ET.SubElement(header, qn("text", "p"), {qn("text", "style-name"): "Header"})
        ET.SubElement(header_paragraph, qn("text", "chapter"), {
            qn("text", "display"): "name",
            qn("text", "outline-level"): "1",
        })
        footer = ET.SubElement(master, qn("style", "footer"))
        footer_paragraph = ET.SubElement(footer, qn("text", "p"), {qn("text", "style-name"): "Footer"})
        ET.SubElement(footer_paragraph, qn("text", "page-number"), {
            qn("text", "select-page"): "current",
        })


def generate_odt(theme: Theme, destination: Path) -> Path:
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_suffix(destination.suffix + ".tmp")
    source = next((path for path in (BASE_ODT, GENERATED_ODT, REFERENCE_ODT) if path.is_file()), REFERENCE_ODT)
    with ZipFile(source) as archive:
        styles = read_xml(archive, "styles.xml")
    update_styles(styles, theme)
    _set_running_content(styles)
    rewrite_zip(source, temporary, {"styles.xml": xml_bytes(styles)})
    temporary.replace(destination)
    return destination


def _automatic_style(root: ET.Element, name: str, family: str) -> ET.Element:
    styles = root.find(qn("office", "automatic-styles"))
    if styles is None:
        styles = ET.Element(qn("office", "automatic-styles"))
        root.insert(0, styles)
    for element in styles.findall(qn("style", "style")):
        if element.get(qn("style", "name")) == name and element.get(qn("style", "family")) == family:
            return element
    return ET.SubElement(styles, qn("style", "style"), {
        qn("style", "name"): name,
        qn("style", "family"): family,
    })


def _format_content(content: ET.Element, theme: Theme) -> None:
    table_style = _automatic_style(content, "LpTable", "table")
    set_attributes(child(table_style, qn("style", "table-properties")), {
        qn("style", "width"): "100%",
        qn("table", "align"): "margins",
    })
    cell_styles = {}
    for name, color in (
        ("LpHeaderCell", "#D9EAF7"),
        ("LpStripeCell", theme.colors["table_stripe"]),
        ("LpPlainCell", "#FFFFFF"),
    ):
        style = _automatic_style(content, name, "table-cell")
        set_attributes(child(style, qn("style", "table-cell-properties")), {
            qn("fo", "background-color"): color,
        })
        cell_styles[name] = style
    caption_style = _automatic_style(content, "LpCaption", "paragraph")
    caption_style.set(qn("style", "parent-style-name"), "Caption")
    set_attributes(child(caption_style, qn("style", "paragraph-properties")), {
        qn("fo", "background-color"): theme.colors["caption_yellow"],
    })
    for table in content.findall(".//table:table", NS):
        table.set(qn("table", "style-name"), "LpTable")
        for row_index, row in enumerate(table.findall(".//table:table-row", NS)):
            style_name = "LpHeaderCell" if row_index == 0 else ("LpStripeCell" if row_index % 2 else "LpPlainCell")
            for cell in list(row.findall("table:table-cell", NS)) + list(row.findall("table:covered-table-cell", NS)):
                cell.set(qn("table", "style-name"), style_name)
    for paragraph in content.findall(".//text:p", NS):
        if paragraph.get(qn("text", "style-name")) in {"Caption", "ImageCaption", "FigureCaption"}:
            paragraph.set(qn("text", "style-name"), "LpCaption")


def format_odt_document(path: Path, theme: Theme) -> Path:
    temporary = path.with_suffix(path.suffix + ".tmp")
    with ZipFile(path) as archive:
        styles = read_xml(archive, "styles.xml")
        content = read_xml(archive, "content.xml") if "content.xml" in archive.namelist() else None
    update_styles(styles, theme)
    _set_running_content(styles)
    replacements = {"styles.xml": xml_bytes(styles)}
    if content is not None:
        _format_content(content, theme)
        replacements["content.xml"] = xml_bytes(content)
    rewrite_zip(path, temporary, replacements)
    temporary.replace(path)
    return path
