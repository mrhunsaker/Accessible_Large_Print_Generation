# Editable large-print templates

The template system generates matching accessible bases for **DOCX**, **ODT**,
and **LaTeX**. It uses Pandoc for document conversion and small, standard-library
Python helpers for package-level styling. It does not require LibreOffice or a
Word macro runtime.

## Canonical theme

Edit [`templates/theme.json`](../templates/theme.json) to change the shared
base. The default is **24 pt**, with an allowed baseline range of **14–42 pt**.
The font choices are Atkinson Hyperlegible, Verdana, Tahoma, Arial, Liberation
Sans, DejaVu Sans, and Noto Sans. Atkinson Hyperlegible is the default; LaTeX
falls back to DejaVu Sans or Latin Modern Roman when the selected font is not
installed.

The default page is US Letter with 0.5-inch margins. The theme also defines the
text, table-stripe, caption-yellow, and reference-pink colors. Heading, caption,
and reference-page sizes are derived from the baseline rather than maintained as
independent values.

## Generate the bases

From the repository root, with Pandoc 3.15 or newer available as `pandoc` (or
set `PANDOC` to its executable):

```sh
uv run --locked python -m template_system generate
```

This writes:

- `templates/odt/LargePrint-reference.odt`
- `templates/docx/LargePrint-reference.docx`
- `templates/latex/large-print.sty`
- `templates/latex/large-print.tex`
- `templates/theme.json`

Use `--font-size 14`, `--font-size 24`, or any value through `--font-size 42`,
and optionally `--font-family`, to generate a different base:

```sh
uv run --locked python -m template_system generate \
  --font-size 24 --font-family "Atkinson Hyperlegible"
```

### Edit a base once

The generated DOCX and ODT references can be opened and edited in a word
processor. To make a manual base authoritative, save a copy as
`templates/docx/base.docx` or `templates/odt/base.odt`. A `base` file takes
precedence over the generated reference and the original checked-in ODT.

For LaTeX, copy `large-print.sty` and `large-print.tex` to `base.sty` and
`base.tex` in `templates/latex/`, then edit those files. When present, the LaTeX
base files are used by later generation and rendering. Concrete values in a
copied base are preserved; `@@NAME@@` placeholders are still replaced from the
theme. Remove a base file to return to the built-in generated template.

## Render Markdown

The render command applies the selected Lua filters and always appends
`pandoc/filters/lp-template-reference-page.lua` for reference-page and LaTeX
table handling:

```sh
uv run --locked python -m template_system render input.md output.docx \
  --format docx --font-size 24 --font-family "Atkinson Hyperlegible"
uv run --locked python -m template_system render input.md output.odt \
  --format odt --font-size 24
uv run --locked python -m template_system render input.md output.tex \
  --format latex --font-size 24
```

Repeat `--lua-filter path/to/filter.lua` to include existing filters. The
reference-page filter also works after `lp-tag-reference-page-numbers.lua` and
`lp-format-tagged-page-numbers.lua`.

The LaTeX command writes `.tex` source, not a PDF. Compile it with **LuaLaTeX**.
When using the checked-in generated style, make it visible to TeX:

```sh
TEXINPUTS="$PWD/templates/latex:" \
  lualatex -interaction=nonstopmode -halt-on-error output.tex
```

For a custom generated theme, generate into a temporary directory and put its
`latex` directory on `TEXINPUTS` in the same way. CI renders a fixture and
compiles it with LuaLaTeX; a successful Pandoc conversion alone is not a PDF
compile check.

## Formatting contract

| Feature | DOCX / ODT / LaTeX behavior |
|---|---|
| Baseline font | 14–42 pt, default 24 pt; selectable accessible font families |
| Running header | Current level-1 chapter only; lower-level headings do not replace it |
| Physical page number | Footer page field in DOCX/ODT and `\thepage` in LaTeX |
| Print reference page | Pink reference-page line with the original print page value at both ends; this is not the output PDF page number |
| Tables | Full text/page width with alternating striped rows and a repeating header where supported |
| Image descriptions | Alternative text is retained; the caption/description has a yellow background, not the image |
| LaTeX engine | LuaLaTeX, with Pandoc 3.15 compatibility macros and full-width table columns |

The reference-page source form is a standalone `$pg12` paragraph, or the
existing `Print Pg Num` custom-style path. The pink treatment is deliberately
separate from the footer’s physical page number.

## Accessibility and parity notes

These templates provide a consistent starting point, not a certified
line-by-line reconstruction of every VistaType `.dotx`/`.dotm` setting. The
uploaded `LargePrintTemplate.dotx` and `LPandBRL.dotm` are now present under
`reference-doc/`; the DOTX supplies the large-print style/geometry reference,
while the DOTM is macro/source evidence rather than a drop-in reference because
its own style catalog is minimal and its margins differ. The upstream
[`jerrywhittaker/vistatype-lp`](https://github.com/jerrywhittaker/vistatype-lp)
repository also provides full VBA source at commit `63e142d9` for behavioral
comparison. Exact parity still requires the appropriate BANA assets and review
of heading navigation, alternative text, table headers, reading order,
contrast, print output, and upstream license/provenance.

See [the accessibility guide](ACCESSIBILITY.md) for the manual review checklist
and [the pipeline diagrams](pipelines.md#editable-template-pipeline) for the
processing decisions.
