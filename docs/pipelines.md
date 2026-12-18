# Pipelines and decision points

These diagrams summarize the two ways to run the project: directly through
Pandoc or through the local NiceGUI application. They are navigation aids, not
a substitute for reviewing the generated document. Each diagram is followed by
a text description of its decisions.

## Command-line conversion pipeline

```mermaid
flowchart LR
  A["Markdown, DOCX, or ODT input"] --> B["Pandoc reads the source"]
  B --> C{"Choose a filter family"}
  C -- "Large print" --> D["Large-print Lua filters"]
  C -- "Braille" --> E["Braille Lua filters"]
  C -- "Custom selection" --> F["Selected Lua filters"]
  D --> G["Apply filters in registry order"]
  E --> G
  F --> G
  G --> H{"Choose an output format"}
  H -- "HTML" --> I["Create standalone HTML"]
  H -- "ODT or DOCX" --> J["Select a reference document or editable template"]
  H -- "LaTeX" --> M["Generate the LuaLaTeX template"]
  I --> K["Pandoc writes the output"]
  J --> K
  M --> K
  K --> L["Review accessibility and reading order"]
```

The important decisions are:

- Choose large-print, braille, or custom filters; do not accidentally combine
  incompatible cleanup or math variants.
- Keep page-number tagging before page-number formatting.
- Choose HTML for a standalone preview, ODT/DOCX with a reference document or
  editable template, or LaTeX for LuaLaTeX compilation.
- Review the result rather than treating a successful conversion as an
  accessibility certification.

## GUI transformation and preview pipeline

```mermaid
flowchart TD
  A["Markdown and settings in NiceGUI"] --> B["POST /api/transform"]
  B --> C{"Input and options valid?"}
  C -- "No" --> D["Return a validation error"]
  C -- "Yes" --> E["Run baseline and filtered Pandoc conversions"]
  E --> F{"Preview mode?"}
  F -- "Rendered HTML" --> G["Sandboxed HTML preview"]
  F -- "Plain text or diff" --> H["Plain text and unified diff"]
  F -- "Native AST" --> I["Native AST output"]
  E --> J["Isolated filter impacts and warnings"]
  J --> K["Review the result"]
  K --> L{"Download format?"}
  L -- "HTML" --> M["HTML download"]
  L -- "ODT or DOCX" --> N["Template or reference document and download"]
  L -- "LaTeX" --> O["Editable LaTeX template and download"]
```

The GUI validates filter IDs and options before invoking Pandoc. Validation
errors are returned without a document conversion. Successful requests produce
the selected preview plus warnings and per-filter comparisons. Downloads use
the same validated filters and options. ODT and DOCX can use the editable
template or legacy reference document; LaTeX always uses the editable template.

## Filter-selection decisions

```mermaid
flowchart TD
  A{"Pipeline preset?"} --> B["Large Print preset"]
  A --> C["Braille preset"]
  A --> D["Custom checkbox selection"]
  B --> E{"Conflicting variants?"}
  C --> E
  D --> E
  E -- "Yes" --> F["Show an accessibility warning"]
  E -- "No" --> G["Run filters in registry order"]
  F --> G
  G --> H["Inspect the preview and isolated impacts"]
```

Large Print and Braille presets are starting points, not mandatory combinations.
Custom selection allows individual filters, while the warning path highlights
potentially conflicting large-print and braille rules for review.

## Editable template pipeline

```mermaid
flowchart TD
  A["Markdown and selected Lua filters"] --> B{"Output format?"}
  B -- "DOCX or ODT" --> C["Generate or reuse the editable reference base"]
  B -- "LaTeX" --> D["Generate large-print.sty and Pandoc template"]
  C --> E["Pandoc 3.15 conversion"]
  D --> E
  E --> F["Template Lua filter: reference pages and table widths"]
  F --> G{"Format"}
  G -- "DOCX" --> H[" OOXML styles, tables, header, and footer"]
  G -- "ODT" --> I["ODF styles, tables, chapter header, and footer"]
  G -- "LaTeX" --> J["LuaLaTeX-ready source"]
  H --> K["Accessibility and print review"]
  I --> K
  J --> L["Compile with LuaLaTeX"]
  L --> K
```

The theme is edited once in `templates/theme.json`, or in an optional `base`
file for manual customization. DOCX and ODT postprocessing keeps table and
caption styling consistent. LaTeX uses chapter-level headings, a chapter-only
running header, a footer page number, full-width striped tables, yellow figure
captions, and a separate pink print-reference-page macro.

## Related guides

- [Editable templates](TEMPLATES.md) for generation, base editing, and LuaLaTeX.
- [End-to-end workflows](end-to-end-workflows.md) for concrete Pandoc commands.
- [Large Print Studio](GUI.md) for the interactive controls and API routes.
- [Accessibility guide](ACCESSIBILITY.md) for manual review criteria.
- [Command map](COMMAND_MAP.md) for operations that have no Pandoc AST equivalent.
