from __future__ import annotations

import argparse
import asyncio
import base64
import ipaddress
from pathlib import Path
from typing import Optional
from urllib.parse import urlparse

from fastapi import Body, Request
from fastapi.responses import JSONResponse, Response
from nicegui import app, ui

if __package__:
    from gui import core
else:
    import core

FILTERS = core.FILTERS
FILTER_BY_ID = core.FILTER_BY_ID
PRESETS = core.PRESETS
UTILITY_ACTIONS = core.UTILITY_ACTIONS
RequestError = core.RequestError
PandocError = core.PandocError
normalize_options = core.normalize_options
normalize_filter_ids = core.normalize_filter_ids
normalize_markdown = core.normalize_markdown
normalize_preview = core.normalize_preview
normalize_output_format = core.normalize_output_format
transform_document = core.transform_document
download_document = core.download_document
run_utility = core.run_utility

LATTE = {
    "base": "#eff1f5",
    "mantle": "#e6e9ef",
    "crust": "#dce0e8",
    "text": "#4c4f69",
    "subtext": "#6c6f85",
    "surface": "#ccd0da",
    "blue": "#1e66f5",
    "lavender": "#7287fd",
    "sapphire": "#209fb5",
    "sky": "#04a5e5",
    "teal": "#179299",
    "green": "#40a02b",
    "yellow": "#df8e1d",
    "orange": "#fe640b",
    "red": "#d20f39",
    "pink": "#ea76cb",
    "mauve": "#8839ef",
}

SAMPLE_MARKDOWN = """# Chapter One

This   is a test paragraph with -- an en dash issue and a "quoted phrase".

12

A13

1. Who killed Cock Robin?

a. the Sparrow b. the Fly c. the Fish d. the Beetle
"""

SECURITY_HEADERS = {
    "Content-Security-Policy": (
        "default-src 'self'; script-src 'self' 'unsafe-inline' 'unsafe-eval'; "
        "style-src 'self' 'unsafe-inline'; img-src 'self' data:; "
        "connect-src 'self' ws: wss:; font-src 'self' data:; "
        "object-src 'none'; base-uri 'none'; form-action 'self'; "
        "frame-ancestors 'none'; frame-src 'self' data:"
    ),
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
    "Cache-Control": "no-store",
}

app.config.quasar_config["brand"].update(
    {
        "primary": LATTE["blue"],
        "secondary": LATTE["lavender"],
        "accent": LATTE["mauve"],
        "dark": LATTE["crust"],
        "positive": LATTE["green"],
        "negative": LATTE["red"],
        "info": LATTE["sky"],
        "warning": LATTE["yellow"],
    }
)


def aria(element, **attributes):
    for name, value in attributes.items():
        element.props[name.replace("_", "-")] = value
    return element


def tooltip(element, text: str, label: Optional[str] = None):
    element.tooltip(text)
    if label:
        element.props["aria-label"] = label
    return element


def heading(text: str, level: int = 2, classes: str = ""):
    element = ui.label(text)
    if classes:
        element.classes(classes)
    element.props["role"] = "heading"
    element.props["aria-level"] = str(level)
    return element


def text_area(label: str, value: str = "", readonly: bool = False, tooltip_text: str = ""):
    element = ui.textarea(label, value=value)
    element.props["aria-label"] = label
    if readonly:
        element.props["readonly"] = True
        element.classes("lp-readonly")
    if tooltip_text:
        tooltip(element, tooltip_text, label)
    return element


def select(label: str, options: dict, value: str, tooltip_text: str, on_change=None):
    element = ui.select(options, label=label, value=value, on_change=on_change)
    tooltip(element, tooltip_text, label)
    return element


def checkbox(label: str, value: bool, tooltip_text: str, on_change=None):
    element = ui.checkbox(label, value=value, on_change=on_change)
    tooltip(element, tooltip_text, label)
    return element


def button(label: str, on_click, tooltip_text: str, secondary: bool = False):
    element = ui.button(
        label,
        on_click=on_click,
        color=None if secondary else LATTE["blue"],
    )
    if secondary:
        element.classes("lp-secondary-button")
    tooltip(element, tooltip_text, label)
    return element


def preview_document(html: str) -> str:
    policy = '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; img-src data:; style-src \'unsafe-inline\'">'
    if "<head>" in html:
        return html.replace("<head>", "<head>" + policy, 1)
    return policy + html


def validate_loopback_host(value: str) -> str:
    try:
        address = ipaddress.ip_address(value)
    except ValueError as error:
        raise ValueError("host must be a loopback IP address") from error
    if not address.is_loopback:
        raise ValueError("host must be a loopback IP address")
    return value


def error_response(error: Exception) -> JSONResponse:
    if isinstance(error, core.RequestError):
        status = 400
    elif isinstance(error, core.PandocError):
        status = error.status_code
    else:
        status = 500
    message = str(error) if status != 500 else "Internal server error"
    return JSONResponse(status_code=status, content={"error": message})


def with_security_headers(response):
    for name, value in SECURITY_HEADERS.items():
        response.headers[name] = value
    return response


@app.middleware("http")
async def security_middleware(request: Request, call_next):
    if request.method == "POST":
        content_length = request.headers.get("content-length")
        if content_length:
            try:
                too_large = int(content_length) > core.MAX_REQUEST_BYTES
            except ValueError:
                return with_security_headers(JSONResponse(status_code=400, content={"error": "invalid content length"}))
            if too_large:
                return with_security_headers(JSONResponse(status_code=413, content={"error": "request exceeds the 12 MiB limit"}))
        host = request.headers.get("host", "")
        hostname = urlparse("//" + host).hostname or ""
        try:
            loopback = ipaddress.ip_address(hostname).is_loopback
        except ValueError:
            loopback = hostname.lower() == "localhost"
        origin = request.headers.get("origin")
        if not loopback or (origin and origin != f"http://{host}"):
            return with_security_headers(JSONResponse(status_code=400, content={"error": "cross-origin requests are not allowed"}))
    response = await call_next(request)
    if request.url.path == "/" and response.headers.get("content-type", "").startswith("text/html"):
        chunks = []
        async for chunk in response.body_iterator:
            chunks.append(chunk)
        body = b"".join(chunks).decode("utf-8")
        body = body.replace("<html>", '<html lang="en-US">', 1)
        headers = {name: value for name, value in response.headers.items() if name.lower() != "content-length"}
        response = Response(
            content=body,
            status_code=response.status_code,
            headers=headers,
            media_type="text/html; charset=utf-8",
        )
    return with_security_headers(response)


@app.get("/api/health")
def api_health():
    return {"status": "ok"}


@app.get("/api/filters")
def api_filters():
    return {"filters": core.FILTERS, "presets": core.PRESETS, "template": core.template_info()}


@app.post("/api/transform")
def api_transform(payload: dict = Body(...)):
    try:
        return core.transform_document(payload)
    except Exception as error:
        return error_response(error)


@app.post("/api/download")
def api_download(payload: dict = Body(...)):
    try:
        data, filename, content_type = core.download_document(payload)
        return Response(
            content=data,
            media_type=content_type,
            headers={"Content-Disposition": f'attachment; filename="{filename}"'},
        )
    except Exception as error:
        return error_response(error)


@app.post("/api/utilities")
def api_utilities(payload: dict = Body(...)):
    try:
        return {"output": core.run_utility(payload)}
    except Exception as error:
        return error_response(error)


class Studio:
    def __init__(self):
        self.selected = set(core.PRESETS["large-print"])
        self.reference_data = None
        self.result = None
        self.filter_boxes = {}
        self._updating = False
        self._build()

    def _build(self):
        ui.add_css(Path(__file__).with_name("latte.css"))
        ui.link("Skip to main content", "#main-content").classes("lp-skip-link")
        with ui.element("header"):
            heading("Large Print Studio", 1, "lp-title")
            ui.label("Test accessible large-print transformations locally with Pandoc and NiceGUI.").classes("lp-subtitle")
        main = ui.element("main")
        main.props["id"] = "main-content"
        main.props["tabindex"] = "-1"
        main.props["aria-label"] = "Large Print Studio workspace"
        with main:
            workspace = ui.row().classes("lp-workspace")
            with workspace:
                with ui.column().classes("lp-settings"):
                    self._build_settings()
                with ui.column().classes("lp-main"):
                    self._build_workspace()
            self._build_utilities()
        with ui.element("footer"):
            ui.label("Local-only application. Review output with accessibility and braille experts before production use.").classes("lp-footer")

    def _build_settings(self):
        heading("Pipeline settings", 2, "lp-section-title")
        self.preset = select(
            "Pipeline preset",
            {"large-print": "Large Print", "braille": "Braille", "custom": "Custom"},
            "large-print",
            "Choose a preset or customize individual filters.",
            self._preset_changed,
        )
        self.output_format = select(
            "Output format",
            {"html": "HTML", "odt": "ODT", "docx": "DOCX", "latex": "LaTeX (LuaLaTeX)"},
            "html",
            "Choose the format used by the Download button. LaTeX downloads include a LuaLaTeX-ready template.",
        )
        template_info = core.template_info()
        self.template_enabled = checkbox(
            "Use editable large-print template",
            True,
            "Generate ODT and DOCX with the editable theme. LaTeX always uses this template. Disable to use the legacy reference-document path.",
            self._template_changed,
        )
        self.template_font_size = select(
            "Baseline font size",
            {str(number): f"{number} pt" for number in range(14, 43)},
            str(template_info["font_size"]),
            "Choose a baseline font size from 14 through 42 point; the default is 24 point.",
        )
        self.template_font_family = select(
            "Template font",
            {name: name for name in template_info["font_families"]},
            template_info["font_family"],
            "Choose an accessible font for the editable DOCX, ODT, and LaTeX templates.",
        )
        self.translation = select(
            "Translation",
            {"UEB": "UEB", "EBAE": "EBAE"},
            "UEB",
            "Select UEB or EBAE for braille cleanup and page-number tags.",
        )
        self.list_mode = select(
            "Horizontal-list mode",
            {"auto": "Auto", "ordered": "Ordered", "spaced": "Spaced", "tabbed": "Tabbed"},
            "auto",
            "Auto detects ordered lists. Explicit modes apply to the whole document; review tabbed input carefully.",
        )
        self.fill_length = select(
            "Fill-in length",
            {str(number): str(number) for number in range(1, 22)},
            "8",
            "Choose between 1 and 21 underscores for exercise fill-in lines.",
        )
        self.theme = select(
            "Display theme",
            {"latte": "Catppuccin Latte", "contrast": "High contrast"},
            "latte",
            "Choose the Catppuccin Latte scheme or a high-contrast variant.",
            self._theme_changed,
        )
        heading("Lua filters", 3, "lp-section-title")
        ui.label("Filters run in registry order. Use the checkboxes to customize the pipeline.").classes("lp-help")
        for filter_item in core.FILTERS:
            with ui.column().classes("lp-filter"):
                box = checkbox(
                    filter_item["name"],
                    filter_item["id"] in self.selected,
                    filter_item["description"],
                    self._filter_changed,
                )
                box.props["id"] = "filter-" + filter_item["id"]
                self.filter_boxes[filter_item["id"]] = box
                ui.label(filter_item["description"]).classes("lp-filter-description").props["id"] = "description-" + filter_item["id"]
                box.props["aria-describedby"] = "description-" + filter_item["id"]
        heading("Accessibility display", 3, "lp-section-title")
        self.auto_run = checkbox("Auto-run preview after changes", True, "Run the pipeline automatically after a short pause.", self._auto_run_changed)
        self.highlight_changes = checkbox("Highlight before/after changes", True, "Emphasize changed preview text.", self._highlight_changed)
        self.show_warnings = checkbox("Show accessibility warnings", True, "Display pipeline and document-review warnings.", self._warnings_changed)
        self.reduce_motion = checkbox("Reduce motion", False, "Disable non-essential animation and transitions.", self._motion_changed)
        heading("Preview mode", 3, "lp-section-title")
        self.preview_mode = ui.radio(
            {"html": "Rendered", "plain": "Plain text", "diff": "Diff", "native": "Native AST"},
            value="html",
            on_change=self._preview_changed,
        )
        self.preview_mode.props["aria-label"] = "Preview mode"
        tooltip(self.preview_mode, "Choose how the transformation result is displayed.", "Preview mode")
        with ui.row().classes("lp-actions"):
            self.run_button = button("Run pipeline", self.run_pipeline, "Run Pandoc with the selected filters and options.")
            self.download_button = button("Download", self.download_output, "Create the selected output format without changing the source.", secondary=True)
            self.reset_button = button("Reset settings", self.reset_settings, "Restore the Large Print preset and display defaults.", secondary=True)
        self.progress = ui.linear_progress(0, show_value=False).classes("lp-progress")
        self.progress.set_visibility(False)

    def _build_workspace(self):
        self.error = aria(ui.label("").classes("lp-error"), role="alert", aria_live="assertive")
        self.error.set_visibility(False)
        self.tabs = ui.tabs(value="edit").classes("lp-tabs")
        self.tabs.props["aria-label"] = "Workspace layouts"
        self.tabs.props["role"] = "tablist"
        with self.tabs:
            for name, label in (("edit", "Edit"), ("preview", "Preview"), ("compare", "Compare")):
                tab = ui.tab(name, label)
                tab.props["role"] = "tab"
                tab.props["aria-controls"] = "panel-" + name
        self.panels = ui.tab_panels(self.tabs, value="edit", animated=False).classes("lp-panels")
        with self.panels:
            with ui.tab_panel("edit") as panel:
                panel.props["id"] = "panel-edit"
                panel.props["role"] = "tabpanel"
                panel.props["aria-label"] = "Edit Markdown"
                heading("Edit Markdown", 2)
                ui.label("Enter Markdown or load a local file. Raw HTML and smart typography are disabled for deterministic filter testing.").classes("lp-help")
                self.markdown = text_area(
                    "Markdown input",
                    SAMPLE_MARKDOWN,
                    tooltip_text="Edit the Markdown source. The input limit is 1 MiB.",
                )
                self.markdown.classes("lp-markdown")
                self.markdown_upload = ui.upload(
                    label="Load Markdown file",
                    auto_upload=True,
                    max_file_size=core.MAX_MARKDOWN_BYTES,
                    max_total_size=core.MAX_MARKDOWN_BYTES,
                    max_files=1,
                    on_upload=self._markdown_upload,
                )
                tooltip(self.markdown_upload, "Load a local .md or .markdown file (maximum 1 MiB).", "Load Markdown file")
                self.reference_choice = select(
                    "Reference document",
                    {"checked-in": "Checked-in large-print reference", "none": "No custom reference", "custom": "Custom ODT or DOCX file"},
                    "checked-in",
                    "Choose the reference used for ODT and DOCX downloads.",
                    self._reference_choice_changed,
                )
                self.reference_upload = ui.upload(
                    label="Custom reference file",
                    auto_upload=True,
                    max_file_size=core.MAX_REFERENCE_BYTES,
                    max_total_size=core.MAX_REFERENCE_BYTES,
                    max_files=1,
                    on_upload=self._reference_upload,
                )
                tooltip(self.reference_upload, "Upload a custom ODT or DOCX reference document (maximum 8 MiB).", "Custom reference file")
                self.reference_upload.set_visibility(False)
                self.reference_choice.set_enabled(False)
                self.reference_upload.set_enabled(False)
            with ui.tab_panel("preview") as panel:
                panel.props["id"] = "panel-preview"
                panel.props["role"] = "tabpanel"
                panel.props["aria-label"] = "Preview"
                heading("Preview", 2)
                self.status = aria(ui.label("Run the pipeline to create a preview."), role="status", aria_live="polite")
                self.warnings = ui.column().classes("lp-warnings")
                self.warnings.props["aria-label"] = "Accessibility warnings"
                self.rendered = ui.element("iframe")
                self.rendered.props["title"] = "Rendered document preview"
                self.rendered.props["sandbox"] = ""
                self.rendered.classes("lp-rendered")
                self.plain = text_area("Plain text output", readonly=True, tooltip_text="Plain-text result of the selected pipeline.")
                self.native = text_area("Native AST output", readonly=True, tooltip_text="Pandoc native AST result for debugging.")
                self.diff_mobile = text_area("Diff output", readonly=True, tooltip_text="Unified diff between the Markdown input and plain-text output.")
                self._show_preview("html")
            with ui.tab_panel("compare") as panel:
                panel.props["id"] = "panel-compare"
                panel.props["role"] = "tabpanel"
                panel.props["aria-label"] = "Compare"
                heading("Compare", 2)
                heading("Before and after", 3)
                self.diff = text_area("Unified diff", readonly=True, tooltip_text="Compare the original Markdown with the transformed plain text.")
                heading("Isolated filter impact", 3)
                self.impact = ui.column().classes("lp-impact")
                ui.label("Run the pipeline to see each filter’s isolated effect.").classes("lp-help")

    def _build_utilities(self):
        heading("Lua utility tools", 2, "lp-section-title")
        ui.label("These tools call pure Lua helper modules without changing the Markdown pipeline.").classes("lp-help")
        with ui.expansion("DAISY/NIMAS XML page tags").classes("lp-utility"):
            xml_input = text_area("XML input", tooltip_text="DAISY or NIMAS XML containing pagenum elements.")
            self._utility_button("Tag XML page numbers", "dn_xml_tags", xml_input, tooltip_text="Tag page numbers in the XML input.")
        with ui.expansion("Text-file paragraph cleanup").classes("lp-utility"):
            text_input = text_area("Text input", tooltip_text="Hard-wrapped text to reflow into paragraphs.")
            self._utility_button("Clean paragraphs", "dn_text_cleanup", text_input, tooltip_text="Join hard-wrapped lines while preserving blank-line paragraph boundaries.")
        with ui.expansion("Dash, prime, and fraction tools").classes("lp-utility"):
            dash_kind = ui.input("Dash kind", value="em_dash")
            tooltip(dash_kind, "Examples: em_dash, en_dash, hyphen, minus_sign, long_dash, nonbreaking_hyphen.", "Dash kind")
            self._utility_button("Insert dash", "dx_dash", param=dash_kind, tooltip_text="Insert the selected dash character.")
            prime_kind = ui.input("Prime kind", value="single")
            tooltip(prime_kind, "Choose single or double prime.", "Prime kind")
            self._utility_button("Insert prime", "dx_prime", param=prime_kind, tooltip_text="Insert the selected prime character.")
            numerator = ui.input("Numerator", value="1")
            denominator = ui.input("Denominator", value="2")
            self._utility_button("Insert fraction", "dx_fraction", param=numerator, param2=denominator, tooltip_text="Insert a compact Unicode fraction or DBT-coded fraction.")
            fraction_input = text_area("Text containing fractions", tooltip_text="Text to scan for numeric fractions. Dates should be reviewed before encoding.")
            self._utility_button("Encode fractions", "dx_encode_fractions", fraction_input, tooltip_text="Convert numeric fractions to DBT fraction codes.")
        with ui.expansion("Page-number tools").classes("lp-utility"):
            page_input = text_area("Text or page tags, one per line", tooltip_text="Enter text for manual tagging or $pg tags for validation.")
            self._utility_button("Manual large-print tag", "lp_manual_tag", page_input, tooltip_text="Add a $pg tag to one large-print reference page value.")
            self._utility_button("Manual braille tag", "dx_manual_tag", page_input, tooltip_text="Add a $pg tag with the selected UEB or EBAE rules.")
            self._utility_button("Validate tags", "validate_pages", page_input, tooltip_text="Return page values, kinds, and ordering information.")
        with ui.expansion("String formatting tools").classes("lp-utility"):
            format_input = text_area("Text input", tooltip_text="Text to transform with the large-print string helpers.")
            list_param = ui.input("List mode", value="ordered")
            tooltip(list_param, "Use auto, ordered, spaced, or tabbed.", "List mode")
            self._utility_button("Convert horizontal list", "lp_horizontal_list", format_input, param=list_param, tooltip_text="Convert a horizontal list using an explicit string mode.")
            self._utility_button("Compress large-print math", "lp_math", format_input, tooltip_text="Apply large-print math spacing to a string.")
            fill_param = ui.input("Fill-in length", value="8")
            self._utility_button("Create fill-in line", "lp_fill_in", param=fill_param, tooltip_text="Create a fixed-length fill-in line with 1–21 underscores.")
            self._utility_button("Format exercise levels", "lp_exercise", format_input, tooltip_text="Return question/answer counts and List or List 2 styles.")
        self.utility_output = text_area("Utility output", readonly=True, tooltip_text="Result of the most recent Lua utility action.")
        self.utility_status = aria(ui.label(""), role="status", aria_live="polite")

    def _utility_button(self, label, action, input_element=None, param=None, param2=None, tooltip_text=""):
        async def run():
            await self.run_utility(action, input_element, param, param2)

        return button(label, run, tooltip_text or label)

    def _selected_filter_ids(self):
        return [item["id"] for item in core.FILTERS if self.filter_boxes[item["id"]].value]

    def _options(self):
        return {
            "translation": self.translation.value,
            "list_mode": self.list_mode.value,
            "fill_in_length": int(self.fill_length.value),
        }

    def _payload(self, preview=None):
        payload = {
            "markdown": self.markdown.value,
            "filters": self._selected_filter_ids(),
            "options": self._options(),
            "preview": preview or self.preview_mode.value,
            "include_impact": True,
            "template": {
                "enabled": self.template_enabled.value,
                "font_size": int(self.template_font_size.value),
                "font_family": self.template_font_family.value,
            },
        }
        if self.reference_choice.value == "custom" and self.reference_data:
            payload["reference"] = self.reference_data
        return payload

    def _preset_changed(self, event):
        if self._updating or event.value == "custom":
            return
        selected = set(core.PRESETS.get(event.value, []))
        self._updating = True
        try:
            for filter_id, box in self.filter_boxes.items():
                box.set_value(filter_id in selected)
            self.selected = selected
        finally:
            self._updating = False

    def _filter_changed(self, event):
        if self._updating:
            return
        self._updating = True
        try:
            self.preset.set_value("custom")
            self.selected = set(self._selected_filter_ids())
        finally:
            self._updating = False

    async def _auto_run_changed(self, event):
        if event.value and not self._updating:
            await self.run_pipeline()

    def _highlight_changed(self, event):
        self.diff.classes("lp-highlight" if event.value else None, remove=None if event.value else "lp-highlight")
        self.diff_mobile.classes("lp-highlight" if event.value else None, remove=None if event.value else "lp-highlight")

    def _warnings_changed(self, event):
        self.warnings.set_visibility(event.value)

    def _motion_changed(self, event):
        ui.run_javascript(f"document.body.classList.toggle('lp-reduce-motion', {str(event.value).lower()})")

    def _theme_changed(self, event):
        ui.run_javascript(f"document.body.classList.toggle('lp-high-contrast', {str(event.value == 'contrast').lower()})")

    def _preview_changed(self, event):
        self._show_preview(event.value)

    def _template_changed(self, event):
        self.reference_choice.set_enabled(not event.value)
        self.reference_upload.set_enabled(not event.value)

    def _reference_choice_changed(self, event):
        self.reference_upload.set_visibility(event.value == "custom" and not self.template_enabled.value)

    def _show_preview(self, mode):
        self.rendered.set_visibility(mode == "html")
        self.plain.set_visibility(mode == "plain")
        self.native.set_visibility(mode == "native")
        self.diff_mobile.set_visibility(mode == "diff")

    def _markdown_upload(self, event):
        data = event.content.read()
        if len(data) > core.MAX_MARKDOWN_BYTES:
            self._show_error("The Markdown file exceeds the 1 MiB input limit.")
            return
        self.markdown.set_value(data.decode("utf-8", errors="replace"))
        self.error.set_visibility(False)

    def _reference_upload(self, event):
        data = event.content.read()
        if len(data) > core.MAX_REFERENCE_BYTES:
            self._show_error("The reference file exceeds the 8 MiB limit.")
            return
        if not event.name.lower().endswith((".odt", ".docx")):
            self._show_error("Reference files must be ODT or DOCX.")
            return
        self.reference_data = {"name": event.name, "data_base64": base64.b64encode(data).decode("ascii")}
        self.error.set_visibility(False)

    def _show_error(self, message):
        self.error.set_text(message)
        self.error.set_visibility(True)
        ui.notify(message, type="negative", close_button=True)

    def _set_busy(self, busy):
        self.run_button.set_enabled(not busy)
        self.download_button.set_enabled(not busy)
        self.progress.set_visibility(busy)

    def _render_warnings(self, warnings):
        self.warnings.clear()
        self.warnings.set_visibility(self.show_warnings.value and bool(warnings))
        if not warnings:
            return
        with self.warnings:
            heading("Accessibility and pipeline warnings", 3)
            for warning in warnings:
                ui.label(warning).classes("lp-warning-item")

    def _render_impacts(self, results):
        self.impact.clear()
        if not results:
            with self.impact:
                ui.label("No isolated filter results were requested.").classes("lp-help")
            return
        with self.impact:
            for result in results:
                with ui.expansion(f"{result['name']}: {'changed' if result['changed'] else 'no textual change'}").classes("lp-impact-item"):
                    text_area("Isolated filter diff", result["diff"] or "No textual difference from the unfiltered conversion.", readonly=True)

    def _render_result(self, result):
        self.result = result
        self.rendered.props["srcdoc"] = preview_document(result["html"])
        self.rendered.update()
        self.plain.set_value(result["plain"])
        self.native.set_value(result["native"] or "Native AST output was not returned.")
        self.diff.set_value(result["diff"] or "No textual differences.")
        self.diff_mobile.set_value(result["diff"] or "No textual differences.")
        self._render_warnings(result["warnings"])
        self._render_impacts(result["filter_results"])
        self._show_preview(self.preview_mode.value)
        self.status.set_text(f"Pipeline complete: {len(result['filters'])} filter(s) applied.")

    async def run_pipeline(self):
        self.error.set_visibility(False)
        self._set_busy(True)
        self.status.set_text("Running Pandoc and the selected Lua filters…")
        try:
            result = await asyncio.to_thread(core.transform_document, self._payload())
            self._render_result(result)
        except (core.RequestError, core.PandocError) as error:
            self._show_error(str(error))
            self.status.set_text("The pipeline could not complete.")
        except Exception:
            self._show_error("An unexpected error occurred while running the pipeline.")
        finally:
            self._set_busy(False)

    async def download_output(self):
        if not self.template_enabled.value and self.reference_choice.value == "custom" and not self.reference_data:
            self._show_error("Choose a custom reference file before downloading.")
            return
        payload = self._payload()
        payload["format"] = self.output_format.value
        try:
            data, filename, content_type = await asyncio.to_thread(core.download_document, payload)
            ui.download(data, filename=filename, media_type=content_type)
            self.status.set_text(f"Download prepared: {filename}")
        except (core.RequestError, core.PandocError) as error:
            self._show_error(str(error))
        except Exception:
            self._show_error("The download could not be created.")

    def reset_settings(self):
        selected = set(core.PRESETS["large-print"])
        self._updating = True
        try:
            for filter_id, box in self.filter_boxes.items():
                box.set_value(filter_id in selected)
            self.selected = selected
            self.preset.set_value("large-print")
            self.translation.set_value("UEB")
            self.list_mode.set_value("auto")
            self.fill_length.set_value("8")
            self.output_format.set_value("html")
            self.template_enabled.set_value(True)
            self.template_font_size.set_value("24")
            self.template_font_family.set_value(core.template_info()["font_family"])
            self.reference_choice.set_value("checked-in")
            self.reference_choice.set_enabled(False)
            self.reference_upload.set_visibility(False)
            self.reference_upload.set_enabled(False)
            self.theme.set_value("latte")
            self.auto_run.set_value(True)
            self.highlight_changes.set_value(True)
            self.show_warnings.set_value(True)
            self.reduce_motion.set_value(False)
            self.preview_mode.set_value("html")
            self._show_preview("html")
            self.error.set_visibility(False)
            ui.run_javascript("document.body.classList.remove('lp-high-contrast', 'lp-reduce-motion', 'lp-highlight')")
        finally:
            self._updating = False

    async def run_utility(self, action, input_element=None, param=None, param2=None):
        payload = {
            "action": action,
            "input": input_element.value if input_element else "",
            "param": param.value if param else "",
            "param2": param2.value if param2 else "",
            "options": self._options(),
        }
        self.utility_status.set_text("Running Lua utility…")
        try:
            output = await asyncio.to_thread(core.run_utility, payload)
            self.utility_output.set_value(output)
            self.utility_status.set_text("Utility complete.")
            self.error.set_visibility(False)
        except (core.RequestError, core.PandocError) as error:
            self.utility_status.set_text("Utility failed.")
            self._show_error(str(error))
        except Exception:
            self.utility_status.set_text("Utility failed.")
            self._show_error("The utility could not be completed.")


@ui.page("/", title="Large Print Studio", viewport="width=device-width, initial-scale=1", language="en-US")
def index():
    Studio()


def main():
    parser = argparse.ArgumentParser(description="Run the local NiceGUI Large Print Studio")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    try:
        validate_loopback_host(args.host)
    except ValueError:
        parser.error("host must be a loopback IP address")
    if not 0 <= args.port <= 65535:
        parser.error("port must be between 0 and 65535")
    ui.run(
        host=args.host,
        port=args.port,
        title="Large Print Studio",
        viewport="width=device-width, initial-scale=1",
        language="en-US",
        dark=False,
        reload=False,
        show=False,
        show_welcome_message=False,
    )


if __name__ == "__main__":
    main()
