from __future__ import annotations

from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile

NS = {
    "style": "urn:oasis:names:tc:opendocument:xmlns:style:1.0",
    "fo": "urn:oasis:names:tc:opendocument:xmlns:xsl-fo-compatible:1.0",
    "text": "urn:oasis:names:tc:opendocument:xmlns:text:1.0",
    "table": "urn:oasis:names:tc:opendocument:xmlns:table:1.0",
    "draw": "urn:oasis:names:tc:opendocument:xmlns:drawing:1.0",
    "svg": "urn:oasis:names:tc:opendocument:xmlns:svg-compatible:1.0",
    "office": "urn:oasis:names:tc:opendocument:xmlns:office:1.0",
    "w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
    "wp": "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing",
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
    "ct": "http://schemas.openxmlformats.org/package/2006/content-types",
    "pr": "http://schemas.openxmlformats.org/package/2006/relationships",
}
for prefix, uri in NS.items():
    ET.register_namespace(prefix, uri)


def qn(prefix: str, name: str) -> str:
    return f"{{{NS[prefix]}}}{name}"


def child(parent: ET.Element, tag: str, attributes: dict[str, str] | None = None) -> ET.Element:
    element = parent.find(tag)
    if element is None:
        element = ET.SubElement(parent, tag)
    if attributes:
        element.attrib.update(attributes)
    return element


def set_attributes(element: ET.Element, attributes: dict[str, str | None]) -> None:
    for name, value in attributes.items():
        if value is None:
            element.attrib.pop(name, None)
        else:
            element.attrib[name] = str(value)


def xml_bytes(root: ET.Element) -> bytes:
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def read_xml(archive: ZipFile, name: str) -> ET.Element:
    return ET.fromstring(archive.read(name))


def rewrite_zip(source: Path, destination: Path, replacements: dict[str, bytes], additions: dict[str, bytes] | None = None) -> None:
    additions = additions or {}
    with ZipFile(source) as input_archive, ZipFile(destination, "w") as output_archive:
        names = set(input_archive.namelist())
        for info in input_archive.infolist():
            data = replacements.get(info.filename, input_archive.read(info.filename))
            compression = ZIP_STORED if info.filename == "mimetype" else info.compress_type
            output_archive.writestr(info.filename, data, compress_type=compression)
        for name, data in additions.items():
            if name not in names:
                output_archive.writestr(name, data, compress_type=ZIP_DEFLATED)
