# Large Print Text — Pandoc and Lua

[![Tests](https://img.shields.io/github/actions/workflow/status/mrhunsaker/LargePrintText_LuaSystem/tests.yml?branch=master&label=tests)](https://github.com/mrhunsaker/LargePrintText_LuaSystem/actions)
[![Documentation](https://img.shields.io/github/actions/workflow/status/mrhunsaker/LargePrintText_LuaSystem/docs.yml?branch=master&label=docs)](https://github.com/mrhunsaker/LargePrintText_LuaSystem/actions)
[![Pandoc](https://img.shields.io/badge/Pandoc-%E2%89%A5%202.19-2E8B57)](https://pandoc.org/)
[![Lua filters](https://img.shields.io/badge/Lua-Pandoc%20filters-2C2D72)](https://pandoc.org/lua-filters/)
[![NiceGUI](https://img.shields.io/badge/NiceGUI-2.24.2-1E66F5)](https://nicegui.io/)
[![Catppuccin Latte](https://img.shields.io/badge/Catppuccin-Latte-8839EF)](https://catppuccin.com/)
[![Issues](https://img.shields.io/github/issues/mrhunsaker/LargePrintText_LuaSystem)](https://github.com/mrhunsaker/LargePrintText_LuaSystem/issues)
[![PRs welcome](https://img.shields.io/badge/PRs-welcome-2E8B57)](https://github.com/mrhunsaker/LargePrintText_LuaSystem/pulls)
[![Last commit](https://img.shields.io/github/last-commit/mrhunsaker/LargePrintText_LuaSystem)](https://github.com/mrhunsaker/LargePrintText_LuaSystem/commits/master)

---

[![Accessible](https://img.shields.io/badge/accessible-maidr%20braille%20%2B%20sonification-8f6cff)](https://maidr.ai)
[![Changelog](https://img.shields.io/badge/changelog-v2026.12.15-4f8cff)](CHANGELOG.md)
[![Code of Conduct](https://img.shields.io/badge/code%20of%20conduct-Contributor%20Covenant-ffb547)](CODE_OF_CONDUCT.md)
[![Docs build](https://img.shields.io/github/actions/workflow/status/mrhunsaker/Salient-features-for-CVI/docs.yml?branch=main&label=docs%20build)](https://github.com/mrhunsaker/Salient-features-for-CVI/actions/workflows/docs.yml)
[![Docs deploy](https://github.com/mrhunsaker/Eye_gaze_tracking/actions/workflows/deploy-pages.yml/badge.svg)](https://github.com/mrhunsaker/Eye_gaze_tracking/actions/workflows/deploy-pages.yml)
[![Docs](https://img.shields.io/badge/docs-GitHub%20Pages-4f8cff)](https://mrhunsaker.github.io/Eye_gaze_tracking/)
[![Docs](https://img.shields.io/badge/docs-Zensical%20%2B%20Catppuccin-CBA6F7?logo=materialformkdocs&logoColor=white)](https://mrhunsaker.github.io/Salient-features-for-CVI/)
[![Issues](https://img.shields.io/github/issues/mrhunsaker/Salient-features-for-CVI)](https://github.com/mrhunsaker/Salient-features-for-CVI/issues)
[![Last commit](https://img.shields.io/github/last-commit/mrhunsaker/Salient-features-for-CVI)](https://github.com/mrhunsaker/Salient-features-for-CVI/commits/main)
[![License](https://img.shields.io/badge/license-Apache--2.0-green)](LICENSE)
[![Privacy](https://img.shields.io/badge/privacy-runs%20100%25%20local-37c98b)](docs/privacy.html)
[![PRs welcome](https://img.shields.io/badge/PRs-welcome-ff6b6b)](CONTRIBUTING.md)
[![Pull requests](https://img.shields.io/github/issues-pr/mrhunsaker/Salient-features-for-CVI)](https://github.com/mrhunsaker/Salient-features-for-CVI/pulls)
[![Python](https://img.shields.io/badge/python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Python](https://img.shields.io/badge/python-3.13%2B-3776ab?logo=python&logoColor=white)](pyproject.toml)
[![Repo size](https://img.shields.io/github/repo-size/mrhunsaker/Salient-features-for-CVI)](https://github.com/mrhunsaker/Salient-features-for-CVI)
[![Runs on](https://img.shields.io/badge/runs%20on-laptop%20browser-8f6cff)](#quick-start)
[![Security policy](https://img.shields.io/badge/security-SECURITY.md-blue)](SECURITY.md)
[![Tracking](https://img.shields.io/badge/tracking-MediaPipe%20Face%20Landmarker-0097a7)](https://ai.google.dev/edge/mediapipe/solutions/vision/face_landmarker)
[![uv](https://img.shields.io/badge/runs%20with-uv-de5a76?logo=uv)](https://docs.astral.sh/uv/)
[![uv](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/uv/main/assets/badge/v0.json)](https://docs.astral.sh/uv/)

---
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
- Python 3.9+ for the optional local GUI and its tests.
- NiceGUI 2.24.2, pinned in `requirements-gui.txt`, for the local interface.

The conversion pipeline itself needs only Pandoc and Lua. The GUI additionally
uses NiceGUI; no word-processor macro runtime or Microsoft Word is needed.

## Local accessible GUI

Install the pinned GUI dependency and start the loopback-only Large Print
Studio application:

```sh
python3 -m pip install -r requirements-gui.txt
python3 gui/app.py
```

Open `http://127.0.0.1:8765/`. The NiceGUI interface provides Markdown input,
fourteen filter checkboxes, seven dropdowns, four preview modes, isolated
filter impact, downloads, and Lua utility tools. It uses the Catppuccin Latte
color scheme, keyboard-navigable controls, ARIA labels and live regions,
tooltips, and a skip link, and refuses non-loopback bind addresses. See
[the GUI guide](docs/GUI.md) and [security policy](SECURITY.md).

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
| `lp-horizontal-list-to-vertical.lua` | Convert ordered horizontal lists with at least three markers in auto mode; explicit ordered, spaced, and tabbed modes are available to callers. |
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
| `lp-format-exercise-levels.lua` | Apply `List`/`List 2` custom styles and expand fill-in tabs or single underscores; the GUI can set the fill-in length from 1 to 21. |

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

Install the GUI test dependency and run the Pandoc and GUI test suites from
the repository root:

```sh
python3 -m pip install -r requirements-gui.txt
bash pandoc/test/smoke_test.sh
python3 -m unittest discover -s gui/tests -v
```

The Pandoc test script checks representative text, list, page-number, math, fraction,
spelling-list, and exercise transformations. It does not certify braille
translation or every source format; review production documents with the
appropriate accessibility or braille expert.

## Documentation

- [Project overview](docs/index.md)
- [Local GUI guide](docs/GUI.md)
- [Accessibility guide](docs/ACCESSIBILITY.md)
- [End-to-end workflows](docs/end-to-end-workflows.md)
- [Command map](docs/COMMAND_MAP.md)
- [Source findings and limitations](docs/FINDINGS.md)
- [Contributing](CONTRIBUTING.md)
- [Security policy](SECURITY.md)
- [Changelog](CHANGELOG.md)
- [Code style](CODE_STYLE.md)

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

Issues and PRs are welcome, especially improvements to the Lua filters, GUI,
regression fixtures, and documentation of source-format limitations. Read
[CONTRIBUTING.md](CONTRIBUTING.md) and [CODE_STYLE.md](CODE_STYLE.md) before
starting. Keep new functions individual and Pandoc-compatible, and add coverage
under `pandoc/test/` or `gui/tests/` when behavior changes.
