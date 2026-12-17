# End-to-end Pandoc and LibreOffice workflows

This project contains two related but independently usable paths: a batch Pandoc conversion pipeline and interactive LibreOffice Writer macros. The workflows below follow the repository README and checked-in files.

## Workflow A: convert DOCX or Markdown to the reference ODT

### Prerequisites

- Pandoc 2.19 or newer with Lua filter support (`pandoc --version` should show `+lua`).
- The checked-in `reference-doc/LargePrintTemplate-reference.odt`.
- LibreOffice is required to rebuild the reference ODT from a source `.dotx`, but not for every Pandoc invocation.

### Convert a DOCX

Run this command from the repository root:

```sh
pandoc input.docx -o output.odt \
  --reference-doc=reference-doc/LargePrintTemplate-reference.odt \
  --lua-filter=pandoc/filters/lp-fix-common-file-errors.lua \
  --lua-filter=pandoc/filters/lp-delete-multiple-paragraph-marks.lua \
  --lua-filter=pandoc/filters/lp-tag-reference-page-numbers.lua \
  --lua-filter=pandoc/filters/lp-format-tagged-page-numbers.lua \
  --lua-filter=pandoc/filters/lp-horizontal-list-to-vertical.lua
```

For Markdown, replace `input.docx` with `input.md`. Change the output path as appropriate; do not overwrite the source file.

### Why the filter order matters

1. `lp-fix-common-file-errors.lua` runs first to normalize text before later pattern matching.
2. `lp-delete-multiple-paragraph-marks.lua` removes redundant empty paragraphs where they remain in the Pandoc AST.
3. `lp-tag-reference-page-numbers.lua` must run before `lp-format-tagged-page-numbers.lua`; the latter formats paragraphs tagged by the former.
4. `lp-horizontal-list-to-vertical.lua` can run after the common text cleanup.

The filters are independent enough to omit when their transformation is not wanted. Keep the page-number filters in the documented relative order. The horizontal-list filter detects ordered marker patterns; it is not a general-purpose conversion of arbitrary space-separated or tab-separated text.

### Validate the output

1. Open `output.odt` in LibreOffice Writer.
2. Inspect page size, margins, fonts, paragraph spacing, headings, lists, and page-number styles.
3. Check any tagged reference-page paragraphs and converted lists against the source.
4. Inspect images, tables, text frames, and special formatting manually.
5. Save a reviewed copy separately from the original.

Run the repository smoke test from the project root:

```sh
bash pandoc/test/smoke_test.sh
```

The smoke test checks representative transformations against fixtures; it does not certify every real-world document.

## Workflow B: install and use the LibreOffice Writer macros

### Install the package

Copy or symlink the entire `lo-macros/vistatype` package into LibreOffice's user Python scripts directory:

| Platform | User Python scripts directory |
|---|---|
| Linux | `~/.config/libreoffice/4/user/Scripts/python/` |
| macOS | `~/Library/Application Support/LibreOffice/4/user/Scripts/python/` |
| Windows | `%APPDATA%\LibreOffice\4\user\Scripts\python\` |

Keep the package directory named `vistatype`; do not scatter its modules into unrelated directories. The UNO Python bridge must be available to the Python runtime used by LibreOffice.

### Run a macro in Writer

1. Open the target document in LibreOffice Writer.
2. Place the cursor in the target paragraph for cursor-position commands, or select the relevant text for selection-based commands.
3. Open **Tools → Macros → Organize Macros → Python**.
4. Navigate to `vistatype.entrypoints` and run the intended entry point.
5. For frequent use, assign the entry point to a toolbar button, menu item, or keyboard shortcut through **Tools → Customize**.
6. Inspect the modified document and save a separate reviewed copy.

The entry points map to the documented command names. Consult [the command map](COMMAND_MAP.md) to distinguish implemented, partial, and unfinished behavior before choosing a command.

## Workflow C: call a macro function from a Python script

The README documents direct calls through a live UNO connection. A minimal pattern is:

```python
import sys
sys.path.insert(0, "lo-macros/tests")
sys.path.insert(0, "lo-macros")

from uno_harness import LOSession
from vistatype.lp import reference_pages

with LOSession() as lo:
    doc = lo.open("/path/to/document.odt")
    tagged_count = reference_pages.auto_tag_page_numbers(doc)
    print(f"Tagged {tagged_count} reference page numbers")
    doc.store()
    doc.close(False)
```

Use a copy of the document while testing automation. Ensure the test Python can import LibreOffice's `uno` module and that LibreOffice is installed and accessible to the harness.

## Production review checklist

- Preserve the original source document and work on a copy.
- Record the Pandoc version, LibreOffice version, filter list, and macro command names.
- Compare page geometry and styles against the intended template.
- Check reading order, headings, lists, tables, images, and page references.
- Verify all large-print and braille-specific formatting with the relevant production standards and a qualified reviewer.
- Do not assume that a successful conversion or smoke test guarantees accessible or braille-correct output.

This repository is a reconstruction of documented behavior, not a line-by-line translation of the original macro source. Review [FINDINGS.md](FINDINGS.md) for known gaps and uncertainty before relying on a command in production.
