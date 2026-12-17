# VistaType LP: LibreOffice and Pandoc System

An open-source reconstruction of the VistaType LP / BANA Braille Template macro suite for LibreOffice and Pandoc. It has two related but independently usable components:

1. A Pandoc conversion pipeline using Lua filters and a verified reference `.odt` template.
2. A Python/UNO macro package for LibreOffice Writer, providing interactive document-formatting commands.

This is a reconstruction of documented behavior, not a line-by-line VBA translation. The original macro source could not be reliably recovered; known gaps and implementation decisions are explicitly documented in the repository.

*Project status: in progress.*

[Source repository](https://github.com/mrhunsaker/LargePrintText_LuaSystem) · [Detailed README](https://github.com/mrhunsaker/LargePrintText_LuaSystem/blob/main/README.md)

## Which component should I use?

| Goal | Component |
|---|---|
| Convert DOCX or Markdown to a styled ODT in a repeatable batch process | Pandoc pipeline |
| Apply formatting commands interactively to the current Writer document or selection | LibreOffice macro package |
| Inspect the reference styles and page geometry | `reference-doc/` |

## Pandoc conversion pipeline

The pipeline combines Lua filters in `pandoc/filters/` with the checked-in reference ODT. The reference document carries the large-print template's fonts, spacing, page geometry, and accessibility styles.

The repository README describes the pipeline as converting DOCX or Markdown to ODT. Consult its exact command examples and filter order before running a production batch. The `pandoc/test/` directory contains smoke-test fixtures and a test script.

## LibreOffice Writer macros

The Python macro package is under `lo-macros/vistatype/`. It uses LibreOffice's UNO API and is intended to be installed as Writer macros, with entry points exposed through `entrypoints.py`. The package includes shared utilities and modules for shared commands, configuration, DAISY/NIMAS/text tools, large-print operations, and braille-related operations.

The detailed README documents the installation path, command map, and API. Use those instructions rather than copying individual Python files into arbitrary locations; UNO macro registration and the LibreOffice user profile matter.

## Known limitations and validation

The project documents that the original VBA implementation was not available as a trustworthy translation source. Some behaviors have therefore been reconstructed from user guides and verified against LibreOffice; other behaviors remain incomplete or uncertain. Review **Known limitations & unfinished work** and `docs/FINDINGS.md` before relying on a command in a production transcription workflow.

For accessible document production, inspect the resulting ODT in LibreOffice and verify page geometry, styles, braille-specific formatting, and reading order. Do not assume that a visually plausible output is automatically correct for braille production.

## Development and testing

Use the repository's smoke tests and documented verification steps when changing filters or macros. Keep regression fixtures for formatting behavior, and document any uncertainty rather than introducing unsupported translation codes or formatting assumptions.

The [repository README](https://github.com/mrhunsaker/LargePrintText_LuaSystem/blob/main/README.md) is the complete command reference and should be consulted for current installation and usage details.

## Detailed technical references

- [Command map](COMMAND_MAP.md)
- [Findings, reconstructed behavior, and known gaps](FINDINGS.md)
- [LibreOffice macro source](https://github.com/mrhunsaker/LargePrintText_LuaSystem/tree/master/lo-macros/vistatype)
- [Pandoc Lua filters](https://github.com/mrhunsaker/LargePrintText_LuaSystem/tree/master/pandoc/filters)
