# Changelog

This project follows the [Keep a Changelog](https://keepachangelog.com/)
format. Versions are not yet formally tagged; unreleased changes are grouped
here until a release is prepared.

## [Unreleased]

### Added

- Local, loopback-only NiceGUI Large Print Studio for interactive Markdown
  filter testing, rendered/plain/diff/native previews, isolated filter impact,
  downloads, and Lua utility tools.
- Catppuccin Latte theme with semantic landmarks, keyboard navigation, ARIA
  labels, live regions, tooltips, a skip link, and reduced-motion support.
- Seven pipeline/display dropdowns, fourteen filter checkboxes, four
  accessibility display options, and four preview modes.
- Extracted Pandoc/Lua backend in `gui/core.py` and NiceGUI API/page regression
  tests.
- README shields.io badges and expanded project documentation.
- Mermaid diagrams for command-line, GUI, template, and filter-selection
  pipelines and decision points.
- Editable DOCX, ODT, and LaTeX template generation with a shared theme,
  14–42 pt baseline sizing (24 pt default), accessible font choices, striped
  full-width tables, yellow figure captions, chapter-only running headers,
  footer page numbers, and pink print-reference-page formatting.
- LuaLaTeX-ready Pandoc templates and a CI compile check, plus template
  regression tests and GUI template/font controls and LaTeX downloads.
- Added `implementation_plan.json`, a source-cited VistaType/BANA gap plan
  covering the uploaded Word assets, the upstream full-source repository, and
  license/provenance review.
- Contributing, security-policy, changelog, code-style, GUI, and accessibility
  guidance.

### Changed

- Required and tested Pandoc 3.15 in CI and refreshed the README badges and
  dependency documentation for the uv-managed NiceGUI 3.19.0 setup.
- Migrated Python dependency management to uv with `pyproject.toml` and
  `uv.lock`, configured Dependabot for uv, updated NiceGUI to 3.19.0, and raised
  the GUI Python requirement to 3.10+.
- Replaced the static frontend with NiceGUI and added GUI dependencies to CI.
- Replaced LibreOffice macro testing with Pandoc and GUI test coverage in CI.
- Added GUI-configurable translation, list-mode, and fill-in-length options
  while preserving existing filter defaults.
- Updated the README and documentation with NiceGUI setup, the Latte scheme,
  local GUI instructions, and accessibility limitations.

### Fixed

- Corrected README shields.io badges to use this repository, remove unrelated
  or duplicate badges, and link only existing project documentation.
- Refreshed README, contributor, and security dependency information for the
  uv-managed NiceGUI 3.19.0 and Python 3.10+ setup.
- Corrected DOCX color values and custom-style registration, preserved editable
  reference bases, and added Pandoc 3.15 LaTeX compatibility definitions.

### Removed

- Removed the Python/UNO LibreOffice macro package and its integration notes
  in the Pandoc-only migration.

### Security

- Restricted the GUI server to loopback addresses and added request validation,
  subprocess allowlists, security headers, and sandboxed previews.
