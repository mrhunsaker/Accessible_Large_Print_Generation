from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Iterable

from template_system.docx import format_docx_document, generate_docx
from template_system.latex import generate_latex
from template_system.odt import format_odt_document, generate_odt
from template_system.theme import ROOT, Theme

TEMPLATE_FILTER = ROOT / "pandoc" / "filters" / "lp-template-reference-page.lua"


def _pandoc() -> str:
    executable = os.environ.get("PANDOC") or shutil.which("pandoc")
    if not executable:
        raise RuntimeError("Pandoc is required to render templates")
    return executable


def _run(command: list[str], environment: dict[str, str] | None = None) -> None:
    result = subprocess.run(command, capture_output=True, text=True, check=False, env=environment)
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or "Pandoc could not render the document")


def _filters(filter_paths: Iterable[Path]) -> list[Path]:
    filters = list(filter_paths)
    if TEMPLATE_FILTER not in filters:
        filters.append(TEMPLATE_FILTER)
    return filters


def render_markdown(
    markdown: str,
    output_format: str,
    destination: Path,
    theme: Theme,
    filter_paths: Iterable[Path] = (),
    extra_environment: dict[str, str] | None = None,
) -> Path:
    if output_format not in {"odt", "docx", "latex"}:
        raise ValueError("template output must be odt, docx, or latex")
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="large-print-template-") as temporary:
        directory = Path(temporary)
        source = directory / "input.md"
        source.write_text(markdown, encoding="utf-8")
        output = directory / ("output." + ("tex" if output_format == "latex" else output_format))
        command = [
            _pandoc(),
            str(source),
            "--from=markdown-smart-raw_html",
            "--to=" + output_format,
            "--output=" + str(output),
        ]
        environment = os.environ.copy()
        if extra_environment:
            environment.update(extra_environment)
        if output_format in {"odt", "docx"}:
            reference = directory / ("reference." + output_format)
            if output_format == "odt":
                generate_odt(theme, reference)
            else:
                generate_docx(theme, reference)
            command.append("--reference-doc=" + str(reference))
        else:
            _, template = generate_latex(theme, directory / "large-print.sty", directory / "large-print.tex")
            command.extend(["--standalone", "--top-level-division=chapter", "--template=" + str(template)])
            environment["TEXINPUTS"] = str(directory) + os.pathsep + environment.get("TEXINPUTS", "")
        for filter_path in _filters(filter_paths):
            command.append("--lua-filter=" + str(filter_path))
        _run(command, environment)
        if output_format == "odt":
            format_odt_document(output, theme)
        elif output_format == "docx":
            format_docx_document(output, theme)
        destination.write_bytes(output.read_bytes())
    return destination


def render_file(
    source: Path,
    destination: Path,
    output_format: str,
    theme: Theme,
    filter_paths: Iterable[Path] = (),
    extra_environment: dict[str, str] | None = None,
) -> Path:
    return render_markdown(
        source.read_text(encoding="utf-8"),
        output_format,
        destination,
        theme,
        filter_paths,
        extra_environment,
    )


def generate_templates(theme: Theme, destination: Path = ROOT / "templates") -> dict[str, Path]:
    generated = {
        "odt": generate_odt(theme, destination / "odt" / "LargePrint-reference.odt"),
        "docx": generate_docx(theme, destination / "docx" / "LargePrint-reference.docx"),
    }
    style, template = generate_latex(
        theme,
        destination / "latex" / "large-print.sty",
        destination / "latex" / "large-print.tex",
    )
    generated["latex_style"] = style
    generated["latex_template"] = template
    return generated
