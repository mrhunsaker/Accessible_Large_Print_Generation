# Large Print Text

This project is a Pandoc and Lua implementation of large-print document
preparation. It combines text-normalization filters with a checked-in
reference ODT that supplies fonts, spacing, page geometry, and accessibility
styles.

The project no longer includes a Python/UNO macro package or LibreOffice
integration. Reusable functions are available as individual files in
`pandoc/filters/` and `pandoc/lua/`.

## Use the pipeline

See the [README](../README.md) for installation requirements and the complete
conversion command, or follow the [end-to-end workflows](end-to-end-workflows.md).

## Development

- [Command map](COMMAND_MAP.md) — original commands and their Pandoc/Lua
  destinations, including operations that have no AST equivalent.
- [Findings and limitations](FINDINGS.md) — source reconstruction notes and
  remaining review risks.
- [Pandoc filters](../pandoc/filters/) — AST transformations.
- [Lua modules](../pandoc/lua/) — pure string, XML, and formatting helpers.
- [Smoke tests](../pandoc/test/smoke_test.sh) — Pandoc-only regression checks.

Project status: in progress. A successful conversion does not by itself certify
accessible or braille-correct output.
