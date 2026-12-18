# End-to-end Pandoc workflows

## Test interactively with Large Print Studio

Run `uv sync --locked`, then `uv run --locked python gui/app.py` from the
repository root, and open `http://127.0.0.1:8765/`. The [GUI guide](GUI.md) describes the
NiceGUI filter controls, Catppuccin Latte theme, preview modes, utility tools,
security boundary, and source-format limitations. The GUI uses the same filters
as the command-line workflow below.

## Convert DOCX or Markdown to ODT

Prerequisites are [Pandoc 3.15 or newer](https://pandoc.org/install.html)
with Lua support and the checked-in
`reference-doc/LargePrintTemplate-reference.odt`.

```sh
pandoc input.docx -o output.odt \
  --reference-doc=reference-doc/LargePrintTemplate-reference.odt \
  --lua-filter=pandoc/filters/lp-fix-common-file-errors.lua \
  --lua-filter=pandoc/filters/lp-delete-multiple-paragraph-marks.lua \
  --lua-filter=pandoc/filters/lp-tag-reference-page-numbers.lua \
  --lua-filter=pandoc/filters/lp-format-tagged-page-numbers.lua \
  --lua-filter=pandoc/filters/lp-horizontal-list-to-vertical.lua
```

For Markdown, replace `input.docx` with `input.md`. Keep the page-number tag
filter before the page-number format filter. Omit filters whose transformations
are not wanted.

## Generate an editable DOCX, ODT, or LaTeX template

Use `uv run --locked python -m template_system generate` to create the bases,
then `uv run --locked python -m template_system render input.md output.docx
--format docx` (or `--format odt` / `--format latex`) to render. The shared
theme defaults to 24 pt and supports 14–42 pt. See [TEMPLATES.md](TEMPLATES.md)
for base editing and the LuaLaTeX compile command.

## Add optional transformations

Add any of these filters to the command when their behavior is needed:

```sh
  --lua-filter=pandoc/filters/sh-apply-title-case.lua \
  --lua-filter=pandoc/filters/lp-compress-linear-math.lua \
  --lua-filter=pandoc/filters/dx-compress-linear-math.lua \
  --lua-filter=pandoc/filters/dx-fix-common-file-errors.lua \
  --lua-filter=pandoc/filters/dx-encode-fractions.lua \
  --lua-filter=pandoc/filters/dx-format-spelling-list.lua \
  --lua-filter=pandoc/filters/dx-tag-reference-page-numbers.lua \
  --lua-filter=pandoc/filters/dx-format-tagged-page-numbers.lua \
  --lua-filter=pandoc/filters/lp-format-exercise-levels.lua
```

Do not enable both math-compression filters or both cleanup filters unless the
different large-print and braille rules are intentionally being applied in
sequence. For braille cleanup and page tags, set `LP_TRANSLATION=EBAE` in the
environment to use EBAE behavior; UEB is the default.

## Use pure Lua helpers

The modules in `pandoc/lua/` can be loaded by a Pandoc Lua script or another
Lua host. For example:

```lua
package.path = "pandoc/lua/?.lua;" .. package.path
local dn = require("dn_tools")
local cleaned_xml = dn.add_pg_tags_to_xml(xml_text)
local cleaned_text = dn.fix_text_file_paragraphs(source_text)
```

`dn_tools.add_pg_tags_to_xml` is intended for XML text supplied by a caller;
it is not an AST filter because Pandoc does not expose DAISY/NIMAS XML as a
document tree.

## Validate output

Run the repository smoke tests:

```sh
bash pandoc/test/smoke_test.sh
uv run --locked python -m unittest discover -s gui/tests -v
uv run --locked python -m unittest discover -s tests -v
```

Then inspect the generated document's reading order, headings, lists, tables,
images, page geometry, and reference-page styles. Preserve the original source
and work on a copy. Do not assume that a successful conversion guarantees
accessible or braille-correct output.
