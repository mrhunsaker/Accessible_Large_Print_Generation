# Changelog

This project follows the [Keep a Changelog](https://keepachangelog.com/)
format. Versions are not yet formally tagged; unreleased changes are grouped
here until a release is prepared.

## [Unreleased]

### Added

- Local, loopback-only Large Print Studio GUI for interactive Markdown filter
  testing, rendered/plain/diff/native previews, isolated filter impact,
  downloads, and Lua utility tools.
- Seven pipeline/display dropdowns, fourteen filter checkboxes, four
  accessibility display options, and four preview modes.
- Python standard-library backend and static accessibility regression tests.
- README shields.io badges and expanded project documentation.
- Contributing, security-policy, changelog, code-style, GUI, and accessibility
  guidance.

### Changed

- Replaced LibreOffice macro testing with Pandoc and GUI test coverage in CI.
- Added GUI-configurable translation, list-mode, and fill-in-length options
  while preserving existing filter defaults.
- Updated the README and documentation with local GUI instructions and
  accessibility limitations.

### Removed

- Removed the Python/UNO LibreOffice macro package and its integration notes
  in the Pandoc-only migration.

### Security

- Restricted the GUI server to loopback addresses and added request validation,
  subprocess allowlists, security headers, and sandboxed previews.
