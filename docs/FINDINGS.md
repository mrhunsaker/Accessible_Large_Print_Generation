# Findings from inspecting the source assets

The PDFs, Office Open XML files, and upstream source were inspected as data.
No Word document or VBA macro was executed. The uploaded assets and the
upstream repository are different versions; their command inventories and
style assumptions must not be merged silently.

## Uploaded `Word.officeUI`

`reference-doc/Word.officeUI` is an Office ribbon/QAT customization XML file.
It contains 58 controls with `onAction` attributes and **45 unique callbacks**:

- `Dx_*` (17) — Braille/BANA macros
- `Lp_*` (17) and `LP_*` (1) — Large Print macros
- `Sh_*` (5) — shared macros
- `MS_*` (3) — Word/application configuration
- `DN_*` (2) — DAISY/NIMAS/text-file tools

The complete callback-to-disposition mapping is in
`implementation_plan.json` under `command_map`. The newer upstream ribbon is
mapped separately under `upstream_command_map`.

## Uploaded `LargePrintTemplate.dotx`

`reference-doc/LargePrintTemplate.dotx` is a macro-free OOXML template; its
package has no `vbaProject.bin`. Static XML inspection found:

- 444 style definitions. Custom large-print styles include List/List 2–5,
  TOC1–TOC5, one-point, Box, Para, Words, Text, PrintPgNum, and the named
  yellow/gray table styles.
- `Normal` uses 18 pt text (OOXML `w:sz="36"` half-points), and Heading 1 uses
  28 pt (`w:sz="56"`). Paragraph and character styles must be distinguished;
  for example, `Para*`/`Box*` are paragraph styles while `Words*`/`Text*` are
  character styles.
- `PrintPgNum` has top/bottom borders, `#F4A3D4` shading, a right tab stop at
  10598 twips, and `keepNext`.
- The section is US Letter (12240 × 15840 twips), with 720-twip (0.5-inch)
  margins and zero gutter.
- `customizations.xml` contains keyboard/style command metadata.

The checked-in ODT remains the legacy Pandoc reference-document path. The
DOTX is now available for direct style and geometry comparisons; it should not
be assumed to be byte-for-byte identical to the ODT.

## Uploaded `LPandBRL.dotm`

`reference-doc/LPandBRL.dotm` is an OOXML macro-enabled template containing
`word/vbaProject.bin`. Static inspection with `olevba 0.60.2` listed 45 VBA
macro streams and recovered form source and strings. Its generic in-memory
VBA-stomping message is not a determination of maliciousness or proof that all
source is unavailable.

The uploaded DOTM is useful for discovering worker names, dialog options, and
literal markers, but it is not a complete, reliable decompilation of every
worker macro. Its own `styles.xml` contains only four styles and its section
margins are 1 inch, so it is not a drop-in large-print reference template.
No macro was run.

## Upstream full source

The original project is now available at
[jerrywhittaker/vistatype-lp](https://github.com/jerrywhittaker/vistatype-lp).
The inspected commit is `63e142d941d44ff2e9e18bf67e60ab92b38f11cd` on `main`.
It contains full VBA source in `src/vba/LPandBrlMacros.bas` (218 procedure
definitions), ribbon callbacks, forms, templates, and documentation.

The upstream README/LICENSE identify GNU GPL v3, and the VBA header says
version 3 or later. This is a behavioral reference, not permission to copy or
closely translate code without reviewing the license and provenance
obligations. No upstream VBA is included in this repository's Pandoc code.
The license/provenance review is a phase-1 item in `implementation_plan.json`.

## Consequences for the Pandoc implementation

- **Reference-page continuation:** the current DX code emits `[[*lec*]]` for
  ranges, while upstream VBA explicitly emits `[[*lec*]][[*i*]]`. This is a
  verification and regression-test item, not a detail to guess.
- **Spelling lists:** upstream form source applies an `Uncontracted` character
  style to the second copy. That style is not present in either supplied
  `styles.xml`; the official BANA template is needed. Do not invent a DBT
  bracket code for uncontracted braille.
- **Exercises and reference pages:** upstream VBA explicitly names
  `Exercise1`, `Exercise2`, `Ex2Nemeth2`, `[[*kps*]]`, `[[*kpe*]]`, and the
  literary/Nemeth reference-page styles. These are test references, subject to
  authoritative BANA/DBT assets and expert review.
- **Templates differ:** DOTX and DOTM have different style catalogs and page
  margins. Use the appropriate asset for the appropriate purpose.
- **Large-print sizing:** upstream describes preserving the reader's character
  size rather than shrinking text to fit. Table and picture reflow must not
  become a reason to reduce font size.

See `implementation_plan.json` for the complete source citations, portability
limits, dependencies, tests, and implementation phases.
