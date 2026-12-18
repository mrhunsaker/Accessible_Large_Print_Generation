# Large Print Text

This project is a Pandoc and Lua implementation of large-print document
preparation. It combines text-normalization filters with a checked-in
reference ODT and editable DOCX/ODT/LaTeX templates that supply fonts, spacing,
page geometry, and accessibility styles.

The project no longer includes a Python/UNO macro package or LibreOffice
integration. Reusable functions are available as individual files in
`pandoc/filters/` and `pandoc/lua/`.

## Use the pipeline

See the [README](https://github.com/mrhunsaker/LargePrintText_LuaSystem/blob/master/README.md) for installation requirements and the complete
conversion command, follow the [end-to-end workflows](end-to-end-workflows.md),
or open the [pipeline and decision diagrams](pipelines.md).

## Local GUI

Use [Large Print Studio](GUI.md) to test filters interactively with NiceGUI,
inspect rendered/plain/diff/native previews, compare isolated filter impact,
and download HTML, ODT, DOCX, or LaTeX output. The Catppuccin Latte interface includes
keyboard navigation, ARIA attributes, tooltips, and a skip link, and the
application binds only to loopback.

## Development

- [Editable templates](TEMPLATES.md) — DOCX, ODT, and LuaLaTeX bases, the
  14–42 pt theme, and manual base editing.
- [Pipelines and decision points](pipelines.md) — Mermaid diagrams for Pandoc,
  NiceGUI, templates, and filter-selection flows.
- [Accessibility guide](ACCESSIBILITY.md) — GUI and generated-document
  acceptance criteria.
- [Command map](COMMAND_MAP.md) — original commands and their Pandoc/Lua
  destinations, including operations that have no AST equivalent.
- [Findings and limitations](FINDINGS.md) — source reconstruction notes and
  remaining review risks.
- [Pandoc filters](https://github.com/mrhunsaker/LargePrintText_LuaSystem/tree/master/pandoc/filters) — AST transformations.
- [Lua modules](https://github.com/mrhunsaker/LargePrintText_LuaSystem/tree/master/pandoc/lua) — pure string, XML, and formatting helpers.
- [Smoke tests](https://github.com/mrhunsaker/LargePrintText_LuaSystem/blob/master/pandoc/test/smoke_test.sh) — Pandoc regression checks.
- [GUI tests](https://github.com/mrhunsaker/LargePrintText_LuaSystem/tree/master/gui/tests) — API, security, and accessibility checks.
- [Contributing](https://github.com/mrhunsaker/LargePrintText_LuaSystem/blob/master/CONTRIBUTING.md),
  [security](https://github.com/mrhunsaker/LargePrintText_LuaSystem/blob/master/SECURITY.md), and
  [code style](https://github.com/mrhunsaker/LargePrintText_LuaSystem/blob/master/CODE_STYLE.md).

Project status: in progress. A successful conversion does not by itself certify
accessible or braille-correct output.
