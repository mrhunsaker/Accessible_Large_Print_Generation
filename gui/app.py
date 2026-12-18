from __future__ import annotations

import argparse
import base64
import binascii
import difflib
import ipaddress
import json
import os
import shutil
import socket
import subprocess
import tempfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Optional
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
STATIC_DIR = Path(__file__).resolve().parent / "static"
MODULE_RUNNER = Path(__file__).resolve().parent / "lua" / "module_runner.lua"
DEFAULT_REFERENCE = ROOT / "reference-doc" / "LargePrintTemplate-reference.odt"
MAX_MARKDOWN_BYTES = 1024 * 1024
MAX_REFERENCE_BYTES = 8 * 1024 * 1024
MAX_REQUEST_BYTES = 12 * 1024 * 1024
PANDOC_TIMEOUT_SECONDS = 60

FILTERS = [
    {
        "id": "lp-fix-common-file-errors",
        "name": "Fix common file errors",
        "path": "pandoc/filters/lp-fix-common-file-errors.lua",
        "description": "Normalize dashes, spaces, primes, small caps, and paragraph edges.",
    },
    {
        "id": "lp-delete-multiple-paragraph-marks",
        "name": "Delete multiple paragraph marks",
        "path": "pandoc/filters/lp-delete-multiple-paragraph-marks.lua",
        "description": "Collapse consecutive empty paragraphs.",
    },
    {
        "id": "sh-apply-title-case",
        "name": "Apply title case",
        "path": "pandoc/filters/sh-apply-title-case.lua",
        "description": "Apply the documented title-casing rules.",
    },
    {
        "id": "lp-horizontal-list-to-vertical",
        "name": "Horizontal list to vertical",
        "path": "pandoc/filters/lp-horizontal-list-to-vertical.lua",
        "description": "Convert safely detected horizontal lists.",
    },
    {
        "id": "lp-compress-linear-math",
        "name": "Large-print math compression",
        "path": "pandoc/filters/lp-compress-linear-math.lua",
        "description": "Remove normal math spaces and add thin spaces around comparisons.",
    },
    {
        "id": "dx-compress-linear-math",
        "name": "Braille math compression",
        "path": "pandoc/filters/dx-compress-linear-math.lua",
        "description": "Keep spaces adjacent to comparison symbols and remove other math spaces.",
    },
    {
        "id": "dx-fix-common-file-errors",
        "name": "Braille file cleanup",
        "path": "pandoc/filters/dx-fix-common-file-errors.lua",
        "description": "Apply UEB or EBAE braille cleanup rules.",
    },
    {
        "id": "dx-encode-fractions",
        "name": "Encode fractions",
        "path": "pandoc/filters/dx-encode-fractions.lua",
        "description": "Convert numeric fractions to DBT fraction codes.",
    },
    {
        "id": "dx-format-spelling-list",
        "name": "Format spelling list",
        "path": "pandoc/filters/dx-format-spelling-list.lua",
        "description": "Duplicate spelling-list entries with two spaces.",
    },
    {
        "id": "lp-tag-reference-page-numbers",
        "name": "Tag large-print page numbers",
        "path": "pandoc/filters/lp-tag-reference-page-numbers.lua",
        "description": "Tag standalone large-print reference page numbers.",
    },
    {
        "id": "dx-tag-reference-page-numbers",
        "name": "Tag braille page numbers",
        "path": "pandoc/filters/dx-tag-reference-page-numbers.lua",
        "description": "Tag page numbers with documented DBT markers.",
    },
    {
        "id": "lp-format-tagged-page-numbers",
        "name": "Format large-print page numbers",
        "path": "pandoc/filters/lp-format-tagged-page-numbers.lua",
        "description": "Apply the Print Pg Num custom style.",
    },
    {
        "id": "dx-format-tagged-page-numbers",
        "name": "Format braille page numbers",
        "path": "pandoc/filters/dx-format-tagged-page-numbers.lua",
        "description": "Apply the BANA reference-page custom style.",
    },
    {
        "id": "lp-format-exercise-levels",
        "name": "Format exercise levels",
        "path": "pandoc/filters/lp-format-exercise-levels.lua",
        "description": "Apply List and List 2 styles and expand fill-in marks.",
    },
]

FILTER_BY_ID = {item["id"]: item for item in FILTERS}
FILTER_ORDER = {item["id"]: index for index, item in enumerate(FILTERS)}
UTILITY_ACTIONS = {
    "dn_xml_tags",
    "dn_text_cleanup",
    "dx_dash",
    "dx_prime",
    "dx_fraction",
    "dx_encode_fractions",
    "lp_manual_tag",
    "dx_manual_tag",
    "validate_pages",
    "lp_horizontal_list",
    "lp_math",
    "lp_fill_in",
    "lp_exercise",
}
PRESETS = {
    "large-print": [
        "lp-fix-common-file-errors",
        "lp-delete-multiple-paragraph-marks",
        "lp-horizontal-list-to-vertical",
        "lp-compress-linear-math",
        "lp-tag-reference-page-numbers",
        "lp-format-tagged-page-numbers",
        "lp-format-exercise-levels",
    ],
    "braille": [
        "dx-fix-common-file-errors",
        "dx-compress-linear-math",
        "dx-encode-fractions",
        "dx-format-spelling-list",
        "dx-tag-reference-page-numbers",
        "dx-format-tagged-page-numbers",
    ],
    "custom": [],
}

STATIC_FILES = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/index.html": ("index.html", "text/html; charset=utf-8"),
    "/styles.css": ("styles.css", "text/css; charset=utf-8"),
    "/app.js": ("app.js", "text/javascript; charset=utf-8"),
}

SECURITY_HEADERS = {
    "Content-Security-Policy": (
        "default-src 'self'; script-src 'self'; style-src 'self'; "
        "img-src 'self' data:; connect-src 'self'; font-src 'self'; "
        "object-src 'none'; base-uri 'none'; form-action 'self'; "
        "frame-ancestors 'none'; frame-src 'self' data:"
    ),
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
}


class RequestError(ValueError):
    pass


class PandocError(RuntimeError):
    def __init__(self, message: str, status_code: int = 422):
        super().__init__(message)
        self.status_code = status_code


def pandoc_executable() -> str:
    configured = os.environ.get("PANDOC")
    executable = configured or shutil.which("pandoc")
    if not executable:
        raise PandocError("Pandoc is not installed or could not be found.", 503)
    return executable


def normalize_options(raw: object) -> dict[str, object]:
    if raw is None:
        raw = {}
    if not isinstance(raw, dict):
        raise RequestError("options must be an object")
    allowed = {"translation", "list_mode", "fill_in_length"}
    if set(raw) - allowed:
        raise RequestError("options contains an unsupported setting")
    translation = str(raw.get("translation", "UEB")).upper()
    if translation not in {"UEB", "EBAE"}:
        raise RequestError("translation must be UEB or EBAE")
    list_mode = str(raw.get("list_mode", "auto")).lower()
    if list_mode not in {"auto", "ordered", "spaced", "tabbed"}:
        raise RequestError("list_mode is not supported")
    fill_in_length = raw.get("fill_in_length", 8)
    if isinstance(fill_in_length, bool) or (
        isinstance(fill_in_length, float) and not fill_in_length.is_integer()
    ):
        raise RequestError("fill_in_length must be an integer from 1 to 21")
    try:
        fill_in_length = int(fill_in_length)
    except (TypeError, ValueError) as exc:
        raise RequestError("fill_in_length must be an integer from 1 to 21") from exc
    if not 1 <= fill_in_length <= 21:
        raise RequestError("fill_in_length must be an integer from 1 to 21")
    return {
        "translation": translation,
        "list_mode": list_mode,
        "fill_in_length": fill_in_length,
    }


def normalize_filter_ids(raw: object) -> list[str]:
    if raw is None:
        return []
    if not isinstance(raw, list) or any(not isinstance(item, str) for item in raw):
        raise RequestError("filters must be a list of filter IDs")
    unknown = set(raw) - set(FILTER_BY_ID)
    if unknown:
        raise RequestError("filters contains an unknown filter")
    return sorted(set(raw), key=FILTER_ORDER.__getitem__)


def normalize_markdown(raw: object) -> str:
    if not isinstance(raw, str):
        raise RequestError("markdown must be text")
    if "\x00" in raw:
        raise RequestError("markdown contains a null byte")
    if len(raw.encode("utf-8")) > MAX_MARKDOWN_BYTES:
        raise RequestError("markdown exceeds the 1 MiB input limit")
    return raw


def normalize_preview(raw: object) -> str:
    preview = str(raw or "html").lower()
    if preview == "diff":
        return "plain"
    if preview not in {"html", "plain", "native"}:
        raise RequestError("preview must be html, plain, diff, or native")
    return preview


def normalize_output_format(raw: object) -> str:
    output_format = str(raw or "html").lower()
    if output_format not in {"html", "odt", "docx"}:
        raise RequestError("output format must be html, odt, or docx")
    return output_format


def write_reference(directory: Path, raw: object) -> Optional[Path]:
    if raw is None:
        return None
    if not isinstance(raw, dict):
        raise RequestError("reference must be an object")
    name = raw.get("name", "")
    if not isinstance(name, str):
        raise RequestError("reference name must be text")
    suffix = Path(name).suffix.lower()
    if suffix not in {".odt", ".docx"}:
        raise RequestError("reference files must be ODT or DOCX")
    encoded = raw.get("data_base64", "")
    if not isinstance(encoded, str) or not encoded:
        raise RequestError("reference data is required")
    if encoded.startswith("data:"):
        encoded = encoded.split(",", 1)[-1]
    try:
        data = base64.b64decode(encoded, validate=True)
    except (binascii.Error, ValueError) as exc:
        raise RequestError("reference data is not valid base64") from exc
    if not data or len(data) > MAX_REFERENCE_BYTES:
        raise RequestError("reference file is empty or exceeds the 8 MiB limit")
    path = directory / ("reference" + suffix)
    path.write_bytes(data)
    return path


def pandoc_environment(options: dict[str, object]) -> dict[str, str]:
    environment = os.environ.copy()
    environment["LP_TRANSLATION"] = str(options["translation"])
    environment["LP_LIST_MODE"] = str(options["list_mode"])
    environment["LP_FILL_IN_LENGTH"] = str(options["fill_in_length"])
    return environment


def invoke_pandoc(
    input_path: Path,
    output_path: Path,
    output_format: str,
    filter_ids: list[str],
    options: dict[str, object],
    reference_path: Optional[Path] = None,
) -> None:
    command = [
        pandoc_executable(),
        str(input_path),
        "--from=markdown-smart-raw_html",
        "--to=" + output_format,
        "--output=" + str(output_path),
    ]
    if output_format == "html":
        command.append("--standalone")
    if output_format in {"odt", "docx"}:
        reference = reference_path or DEFAULT_REFERENCE
        if not reference.is_file():
            raise PandocError("The reference document could not be found.", 503)
        command.append("--reference-doc=" + str(reference))
    for filter_id in filter_ids:
        command.append("--lua-filter=" + str(ROOT / FILTER_BY_ID[filter_id]["path"]))
    try:
        result = subprocess.run(
            command,
            cwd=ROOT,
            env=pandoc_environment(options),
            capture_output=True,
            text=True,
            timeout=PANDOC_TIMEOUT_SECONDS,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise PandocError("Pandoc timed out while processing the document.", 504) from exc
    except OSError as exc:
        raise PandocError("Pandoc could not be started.", 503) from exc
    if result.returncode != 0:
        message = result.stderr.strip() or "Pandoc failed to convert the document."
        raise PandocError(message[-4000:])


def make_diff(before: str, after: str) -> str:
    return "\n".join(
        difflib.unified_diff(
            before.splitlines(),
            after.splitlines(),
            fromfile="input markdown",
            tofile="transformed text",
            lineterm="",
        )
    )


def pipeline_warnings(filter_ids: list[str], options: dict[str, object]) -> list[str]:
    warnings = []
    selected = set(filter_ids)
    if "lp-compress-linear-math" in selected and "dx-compress-linear-math" in selected:
        warnings.append("Both math compression filters are enabled; choose one variant for predictable output.")
    if "lp-fix-common-file-errors" in selected and "dx-fix-common-file-errors" in selected:
        warnings.append("Both cleanup variants are enabled; choose the large-print or braille rule set.")
    if "lp-tag-reference-page-numbers" in selected and "dx-tag-reference-page-numbers" in selected:
        warnings.append("Both page-number taggers are enabled; choose one output family.")
    if options["list_mode"] == "tabbed":
        warnings.append("Pandoc normalizes Markdown tabs to spaces; use the string formatting utility for literal tab-separated input.")
    if not filter_ids:
        warnings.append("No filters are selected; the preview shows the unmodified conversion.")
    warnings.append("Review headings, image alternative text, table headers, and reading order in the output.")
    return warnings


def transform_document(payload: dict[str, object]) -> dict[str, object]:
    markdown = normalize_markdown(payload.get("markdown", ""))
    filter_ids = normalize_filter_ids(payload.get("filters", []))
    options = normalize_options(payload.get("options", {}))
    preview = normalize_preview(payload.get("preview", "html"))
    include_impact = payload.get("include_impact", True)
    if not isinstance(include_impact, bool):
        raise RequestError("include_impact must be true or false")

    with tempfile.TemporaryDirectory(prefix="large-print-gui-") as temporary:
        directory = Path(temporary)
        input_path = directory / "input.md"
        input_path.write_text(markdown, encoding="utf-8")
        baseline_path = directory / "baseline.txt"
        invoke_pandoc(input_path, baseline_path, "plain", [], options)
        baseline = baseline_path.read_text(encoding="utf-8")

        html_path = directory / "output.html"
        invoke_pandoc(input_path, html_path, "html", filter_ids, options)
        html = html_path.read_text(encoding="utf-8")
        plain_path = directory / "output.txt"
        invoke_pandoc(input_path, plain_path, "plain", filter_ids, options)
        plain = plain_path.read_text(encoding="utf-8")
        native = None
        if preview == "native":
            native_path = directory / "output.native"
            invoke_pandoc(input_path, native_path, "native", filter_ids, options)
            native = native_path.read_text(encoding="utf-8")

        impacts = []
        if include_impact:
            for filter_id in filter_ids:
                impact_path = directory / (filter_id + ".txt")
                invoke_pandoc(input_path, impact_path, "plain", [filter_id], options)
                output = impact_path.read_text(encoding="utf-8")
                impacts.append(
                    {
                        "id": filter_id,
                        "name": FILTER_BY_ID[filter_id]["name"],
                        "changed": output != baseline,
                        "diff": make_diff(baseline, output),
                    }
                )

    return {
        "html": html,
        "plain": plain,
        "native": native,
        "diff": make_diff(markdown, plain),
        "filter_results": impacts,
        "warnings": pipeline_warnings(filter_ids, options),
        "filters": filter_ids,
        "options": options,
    }


def download_document(payload: dict[str, object]) -> tuple[bytes, str, str]:
    markdown = normalize_markdown(payload.get("markdown", ""))
    filter_ids = normalize_filter_ids(payload.get("filters", []))
    options = normalize_options(payload.get("options", {}))
    output_format = normalize_output_format(payload.get("format", "html"))
    with tempfile.TemporaryDirectory(prefix="large-print-download-") as temporary:
        directory = Path(temporary)
        input_path = directory / "input.md"
        input_path.write_text(markdown, encoding="utf-8")
        reference_path = write_reference(directory, payload.get("reference"))
        output_path = directory / ("output." + output_format)
        invoke_pandoc(input_path, output_path, output_format, filter_ids, options, reference_path)
        data = output_path.read_bytes()
    return data, "large-print-output." + output_format, {
        "html": "text/html; charset=utf-8",
        "odt": "application/vnd.oasis.opendocument.text",
        "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    }[output_format]


def run_utility(payload: dict[str, object]) -> str:
    action = payload.get("action")
    if action not in UTILITY_ACTIONS:
        raise RequestError("utility action is not supported")
    text = payload.get("input", payload.get("text", ""))
    if not isinstance(text, str):
        raise RequestError("utility input must be text")
    if len(text.encode("utf-8")) > MAX_MARKDOWN_BYTES:
        raise RequestError("utility input exceeds the 1 MiB limit")
    param = payload.get("param", "")
    param2 = payload.get("param2", "")
    if (
        isinstance(param, bool)
        or isinstance(param2, bool)
        or not isinstance(param, (str, int, float))
        or not isinstance(param2, (str, int, float))
    ):
        raise RequestError("utility parameters must be scalar values")
    options = normalize_options(payload.get("options", {}))
    with tempfile.TemporaryDirectory(prefix="large-print-utility-") as temporary:
        directory = Path(temporary)
        input_path = directory / "input.txt"
        output_path = directory / "output.txt"
        empty_path = directory / "empty.md"
        input_path.write_text(text, encoding="utf-8")
        empty_path.write_text("", encoding="utf-8")
        environment = pandoc_environment(options)
        environment.update(
            {
                "LP_GUI_ACTION": str(action),
                "LP_GUI_INPUT": str(input_path),
                "LP_GUI_OUTPUT": str(output_path),
                "LP_GUI_LUA_PATH": str(ROOT / "pandoc" / "lua" / "?.lua"),
                "LP_GUI_PARAM": str(param),
                "LP_GUI_PARAM2": str(param2),
            }
        )
        try:
            result = subprocess.run(
                [
                    pandoc_executable(),
                    str(empty_path),
                    "--from=markdown",
                    "--to=plain",
                    "--lua-filter=" + str(MODULE_RUNNER),
                ],
                cwd=ROOT,
                env=environment,
                capture_output=True,
                text=True,
                timeout=PANDOC_TIMEOUT_SECONDS,
                check=False,
            )
        except subprocess.TimeoutExpired as exc:
            raise PandocError("The Lua utility timed out.", 504) from exc
        except OSError as exc:
            raise PandocError("Pandoc could not be started.", 503) from exc
        if result.returncode != 0 or not output_path.exists():
            message = result.stderr.strip() or "The Lua utility failed."
            raise PandocError(message[-4000:])
        return output_path.read_text(encoding="utf-8")


class LoopbackServer(ThreadingHTTPServer):
    daemon_threads = True


class GuiHandler(BaseHTTPRequestHandler):
    server_version = "LargePrintStudio/1.0"

    def log_message(self, format: str, *args: object) -> None:
        return

    def send_bytes(
        self,
        status: int,
        body: bytes,
        content_type: str,
        extra_headers: Optional[dict[str, str]] = None,
    ) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        for name, value in SECURITY_HEADERS.items():
            self.send_header(name, value)
        for name, value in (extra_headers or {}).items():
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(body)

    def send_json(self, status: int, value: object) -> None:
        body = json.dumps(value, ensure_ascii=False).encode("utf-8")
        self.send_bytes(status, body, "application/json; charset=utf-8")

    def read_json(self) -> dict[str, object]:
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError as exc:
            raise RequestError("invalid Content-Length") from exc
        if length <= 0 or length > MAX_REQUEST_BYTES:
            raise RequestError("request body is empty or too large")
        try:
            payload = json.loads(self.rfile.read(length))
        except (json.JSONDecodeError, UnicodeDecodeError) as exc:
            raise RequestError("request body must be valid JSON") from exc
        if not isinstance(payload, dict):
            raise RequestError("request body must be a JSON object")
        return payload

    def do_GET(self) -> None:
        path = urlparse(self.path).path
        if path == "/api/health":
            self.send_json(200, {"status": "ok"})
            return
        if path == "/api/filters":
            self.send_json(200, {"filters": FILTERS, "presets": PRESETS})
            return
        static = STATIC_FILES.get(path)
        if static is None:
            self.send_json(404, {"error": "Not found"})
            return
        filename, content_type = static
        try:
            body = (STATIC_DIR / filename).read_bytes()
        except OSError:
            self.send_json(404, {"error": "Not found"})
            return
        self.send_bytes(200, body, content_type)

    def validate_origin(self) -> None:
        host = self.headers.get("Host", "")
        hostname = urlparse("//" + host).hostname or ""
        try:
            loopback = ipaddress.ip_address(hostname).is_loopback
        except ValueError:
            loopback = hostname.lower() == "localhost"
        if not loopback:
            raise RequestError("the request host must be loopback")
        origin = self.headers.get("Origin")
        if origin and origin != f"http://{host}":
            raise RequestError("cross-origin requests are not allowed")

    def do_POST(self) -> None:
        path = urlparse(self.path).path
        try:
            self.validate_origin()
            payload = self.read_json()
            if path == "/api/transform":
                self.send_json(200, transform_document(payload))
                return
            if path == "/api/download":
                body, filename, content_type = download_document(payload)
                self.send_bytes(
                    200,
                    body,
                    content_type,
                    {"Content-Disposition": 'attachment; filename="' + filename + '"'},
                )
                return
            if path == "/api/utilities":
                self.send_json(200, {"output": run_utility(payload)})
                return
            self.send_json(404, {"error": "Not found"})
        except RequestError as exc:
            self.send_json(400, {"error": str(exc)})
        except PandocError as exc:
            self.send_json(exc.status_code, {"error": str(exc)})
        except Exception:
            self.send_json(500, {"error": "Internal server error"})


def make_server(host: str, port: int) -> LoopbackServer:
    try:
        address = ipaddress.ip_address(host)
    except ValueError as exc:
        raise ValueError("host must be a loopback IP address") from exc
    if not address.is_loopback:
        raise ValueError("the GUI server only binds to loopback addresses")
    if address.version == 6:
        class IPv6LoopbackServer(LoopbackServer):
            address_family = socket.AF_INET6

        return IPv6LoopbackServer((host, port), GuiHandler)
    return LoopbackServer((host, port), GuiHandler)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the local Large Print Studio GUI")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    if not 0 <= args.port <= 65535:
        parser.error("port must be between 0 and 65535")
    try:
        server = make_server(args.host, args.port)
    except ValueError as exc:
        parser.error(str(exc))
    host, port = server.server_address[:2]
    print(f"Large Print Studio is available at http://{host}:{port}/ (loopback only)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
