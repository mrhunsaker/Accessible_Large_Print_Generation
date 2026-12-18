# Large Print Studio GUI

Large Print Studio is a local, accessible NiceGUI interface for testing the
Pandoc Lua filters against Markdown before producing a document. It does not
upload content to a third party and does not start a public service.

## Start the application

From the repository root, with Python 3.10+, [Pandoc 3.15 or newer](https://pandoc.org/install.html), and [uv](https://docs.astral.sh/uv/):

```sh
uv sync --locked
uv run --locked python gui/app.py
```

Open `http://127.0.0.1:8765/`. Use `--port` to select another local port and
`--host 127.0.0.1` or `--host ::1` for an explicit loopback address. The server
refuses non-loopback bind addresses; do not place it behind a public proxy or
tunnel. See [the security policy](https://github.com/mrhunsaker/LargePrintText_LuaSystem/blob/master/SECURITY.md).

`gui/app.py` contains the NiceGUI page, API routes, and accessibility behavior.
`gui/core.py` contains the filter registry, validation, Pandoc runner,
downloads, and Lua utility dispatcher so those operations can also be used
without the browser.

## Workspace design

The interface has **three layouts**, **nine dropdowns**, **nineteen
checkboxes**, **four preview modes**, and **five utility groups**.

### Layouts

1. **Edit:** Markdown text entry, local file loading, and reference selection.
2. **Preview:** rendered HTML, plain text, diff, or native AST output.
3. **Compare:** cumulative diff and isolated impact for every enabled filter.

The page includes a skip link, header, main landmark, footer, explicit tab and
tabpanel roles, labelled controls, tooltips, and polite status and assertive
error live regions.

### Dropdowns

| Dropdown | Values and purpose |
|---|---|
| Pipeline preset | Large Print, Braille, or Custom filter selection |
| Output format | HTML, ODT, DOCX, or LaTeX (LuaLaTeX-ready source) download |
| Baseline font size | 14–42 pt, default 24 pt |
| Template font | Atkinson Hyperlegible and other accessible font choices |
| Translation | UEB or EBAE for braille cleanup and page tags |
| Horizontal-list mode | Auto, Ordered, Spaced, or Tabbed |
| Fill-in length | 1–21 underscores for exercise formatting |
| Display theme | Catppuccin Latte or High contrast |
| Reference document | Checked-in, none, or a custom ODT/DOCX file |

### Checkboxes and previews

Fourteen checkboxes enable individual filters in registry order. The editable
template checkbox selects the generated theme instead of the legacy reference
path; its font-size and font-family dropdowns configure DOCX, ODT, and LaTeX
downloads. Four accessibility checkboxes control auto-run, change highlighting,
warnings, and reduced motion. The preview radio group offers Rendered, Plain
text, Diff, and Native AST. The five utility groups expose the pure Lua modules
for XML page tags, text cleanup, symbols and fractions, page-number tools, and
string formatting.

## Catppuccin Latte theme

The default scheme uses the Catppuccin Latte palette, including base
`#eff1f5`, text `#4c4f69`, blue `#1e66f5`, and mauve `#8839ef`. The stylesheet
is `gui/latte.css`; NiceGUI's Quasar brand colors use the same palette. The
high-contrast option increases foreground/background separation, and reduced
motion disables non-essential animation and transitions.

## Filter pipeline

The [GUI transformation and decision diagram](pipelines.md#gui-transformation-and-preview-pipeline)
summarizes validation, previews, warnings, and download decisions.

The browser sends Markdown, selected filter IDs, and validated options to
`POST /api/transform`. The server:

1. validates input and option allowlists
2. invokes Pandoc with argument arrays and a timeout
3. applies filters in registry order
4. returns HTML, plain text, an optional native AST, a unified diff, warnings,
   and isolated per-filter diffs

`POST /api/download` creates HTML, ODT, DOCX, or LaTeX output. Template-enabled
ODT/DOCX downloads and all LaTeX downloads use `template_system`; LaTeX files
can be compiled with LuaLaTeX. `POST /api/utilities` runs an allowlisted Lua
module action. `GET /api/filters` provides the registry, presets, and template
font defaults, and `GET /api/health` provides a health check.

The GUI disables raw HTML and smart typography for deterministic filter
testing. Rendered previews use a sandboxed iframe and a restrictive CSP.

### Known source-format limitations

Pandoc's Markdown reader normalizes literal tabs to spaces. The main filter's
Tabbed mode therefore cannot reliably infer tab-separated input from ordinary
Markdown; the GUI displays a warning. Use the string formatting utility with
literal tabs when that explicit mode is required. Other source-format
structures, including drop caps, frames, and live paragraph properties, remain
outside the AST and are documented in [the command map](COMMAND_MAP.md).

## Implementation roadmap

The GUI is the first stage of the accessibility implementation plan:

1. Registry and safe local runner
2. Live preview, diff, and filter-impact inspection
3. Complete large-print and semantic document validation
4. Preprocessors or manual workflows for non-AST original commands
5. Automated and manual accessibility acceptance testing

## Tests

```sh
uv sync --locked
uv run --locked python -m unittest discover -s gui/tests -v
uv run --locked python -m unittest discover -s tests -v
bash pandoc/test/smoke_test.sh
```

The GUI tests cover validation, loopback binding, security headers, NiceGUI
page landmarks and ARIA state, Latte styles, real Pandoc transformations, ODT
and LaTeX downloads, template options, and Lua utilities. The template tests
inspect DOCX/ODT XML and generated LaTeX. See [ACCESSIBILITY.md](ACCESSIBILITY.md)
for the manual review checklist and [TEMPLATES.md](TEMPLATES.md) for base editing.
