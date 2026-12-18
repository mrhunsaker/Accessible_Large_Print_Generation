# Large Print Text — Pandoc and Lua

A Pandoc-based pipeline for producing accessible large-print documents. The
project uses Lua filters to normalize source text and a checked-in reference
document to carry the large-print fonts, spacing, page geometry, and
accessibility styles.

The former Python/UNO macro package and its LibreOffice integration have been
removed. Reusable text transformations are kept as individual Lua filters or
Lua modules under `pandoc/`.

## Requirements

- Pandoc 2.19 or newer with Lua filter support (`pandoc --version` should
  include `+lua`).
- `reference-doc/LargePrintTemplate-reference.odt`, which is checked in and
  does not need to be rebuilt for normal use.

No Python package, word-processor macro runtime, or Microsoft Word is needed
by the conversion pipeline.

## Convert a document

From the repository root:

```sh
pandoc input.docx -o output.odt \
  --reference-doc=reference-doc/LargePrintTemplate-reference.odt \
  --lua-filter=pandoc/filters/lp-fix-common-file-errors.lua \
  --lua-filter=pandoc/filters/lp-delete-multiple-paragraph-marks.lua \
  --lua-filter=pandoc/filters/lp-tag-reference-page-numbers.lua \
  --lua-filter=pandoc/filters/lp-format-tagged-page-numbers.lua \
  --lua-filter=pandoc/filters/lp-horizontal-list-to-vertical.lua
```

Use `input.md` in place of `input.docx` for Markdown input. The output format
can be changed to another Pandoc-supported format when a reference document
for that format is available.

Filter order matters:

1. `lp-fix-common-file-errors.lua` normalizes text before later pattern
   matching.
2. `lp-delete-multiple-paragraph-marks.lua` removes redundant empty
   paragraphs that survive in the AST.
3. `lp-tag-reference-page-numbers.lua` must precede
   `lp-format-tagged-page-numbers.lua`.
4. `lp-horizontal-list-to-vertical.lua` converts safely detected ordered
   horizontal lists.

## Filters

| Filter | Purpose |
|---|---|
| `lp-fix-common-file-errors.lua` | Collapse dash runs and repeated spaces, remove spaces around dashes, convert digit/quote primes, flatten small caps, and trim paragraph-edge spaces. |
| `lp-delete-multiple-paragraph-marks.lua` | Collapse consecutive empty paragraphs to one. |
| `lp-horizontal-list-to-vertical.lua` | Convert ordered horizontal lists with at least three markers into vertical paragraphs. |
| `lp-tag-reference-page-numbers.lua` | Tag standalone Arabic, lettered, range, and Roman-numeral page references with `$pg`. |
| `lp-format-tagged-page-numbers.lua` | Remove `$pg` and apply the `Print Pg Num` custom style. |
| `sh-apply-title-case.lua` | Apply the documented title-casing rules to paragraphs. |
| `lp-compress-linear-math.lua` | Remove normal spaces and put thin spaces around comparison symbols. |
| `dx-compress-linear-math.lua` | Remove math spaces except those adjacent to comparison symbols. |
| `dx-fix-common-file-errors.lua` | Apply the braille cleanup rules; `LP_TRANSLATION=EBAE` also removes spaces around dashes, while UEB preserves them. |
| `dx-encode-fractions.lua` | Convert numeric fractions to the documented DBT fraction codes. |
| `dx-format-spelling-list.lua` | Duplicate each non-empty spelling-list entry with two spaces between copies. |
| `dx-tag-reference-page-numbers.lua` | Tag page references with the DBT continuation and letter-sign codes. Set `LP_TRANSLATION=EBAE` for EBAE roman-numeral handling; the default is UEB. |
| `dx-format-tagged-page-numbers.lua` | Remove `$pg` and apply the `BANA Braille Template Reference Page Number` custom style. |
| `lp-format-exercise-levels.lua` | Apply `List`/`List 2` custom styles and expand fill-in tabs or single underscores. |

Filters that replace paragraph contents intentionally produce plain text
paragraphs. Apply them before filters that need the original inline structure,
and review formatted source material after conversion.

## Lua modules

The modules in `pandoc/lua/` preserve pure helper functions that do not need
to be filters themselves:

- `lp_reference_pages.lua`: page-number classification, automatic and manual
  tagging, formatting, sorting, Roman-numeral conversion, and validation.
- `lp_formatting_tools.lua`: string-based horizontal-list conversion, large
  print math compression, fixed-length fill-in lines, and exercise formatting.
- `dx_formatting_tools.lua`: dash/prime/fraction insertion strings and fraction
  encoding.
- `dx_reference_pages.lua`: DBT-aware automatic and manual page tagging and
  validation.
- `dn_tools.lua`: DAISY/NIMAS XML page tagging and hard-wrapped text cleanup.

Load them from a Pandoc Lua script or another Lua host by adding the directory
to the module path, for example:

```lua
package.path = "pandoc/lua/?.lua;" .. package.path
local dn = require("dn_tools")
local cleaned = dn.fix_text_file_paragraphs(source_text)
```

The XML helper returns transformed XML text; it does not attempt to parse or
rewrite a document through a word-processor object model.

## Operations without a Pandoc AST equivalent

Pandoc filters cannot reproduce cursor selection, dialogs, application view
settings, live paragraph properties, text frames, drop caps, or confirmation
prompts. Those LibreOffice-specific operations were removed rather than
replaced with no-op functions. Use Pandoc's reference-document mechanism for
style and page setup, and review source-format-specific structures separately.

The original command inventory is mapped to the current implementation or to
this limitation in [docs/COMMAND_MAP.md](docs/COMMAND_MAP.md).

## Tests

Run the Pandoc-only smoke tests from the repository root:

```sh
bash pandoc/test/smoke_test.sh
```

The test script checks representative text, list, page-number, math, fraction,
spelling-list, and exercise transformations. It does not certify braille
translation or every source format; review production documents with the
appropriate accessibility or braille expert.

## Documentation

- [Project overview](docs/index.md)
- [End-to-end workflows](docs/end-to-end-workflows.md)
- [Command map](docs/COMMAND_MAP.md)
- [Source findings and limitations](docs/FINDINGS.md)

## Known limitations and unfinished work

See [the command map](docs/COMMAND_MAP.md) for the row-by-row disposition of
the original commands. Remaining work includes:

1. Paper-size, binding, and media-selection options from the template-attach
   workflow; Pandoc handles the reference document's styles and page setup,
   not those interactive choices.
2. Picture and table tools, which need source-format-specific review.
3. BANA-specific exercise, foreign-language, and embedded-page-number styles
   that require a BANA template or exact style definitions.
4. The literal DBT code for forcing uncontracted braille. It is not guessed;
   the spelling-list filter only duplicates entries.

Test production documents before relying on exact parity with the original
add-in. This is a reconstruction from documented behavior, not a certified
line-by-line translation.

## License

The original VistaType LP / BANA Macros add-in's license (quoted from its
user guide) grants broad rights:

> Permission is hereby granted, free of charge, to any individual or
> organization obtaining a copy of this software and its associated
> documentation files, to use the Software without restriction for
> personal, educational, or commercial use. ... The Software is provided
> "as is," without any warranties or conditions of any kind.

This repository's code is a new, independent implementation built from the
original's documented behavior, not its source. No license file is checked
in yet; add one before treating this as a formally licensed open-source
project.

## Acknowledgments

The original VistaType LP and BANA Braille Template macro suite was written
by **Jerry Whittaker** (jerry@thewhittakers.org). This project would not exist
without his work building and documenting tools for large-print and braille
transcription accessibility.

## Contributing

Issues and PRs are welcome, especially improvements to the Lua filters,
regression fixtures, and documentation of source-format limitations. Keep new
functions individual and Pandoc-compatible, and add coverage under
`pandoc/test/` when behavior changes.
