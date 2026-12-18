# Accessibility guide

Accessibility is an acceptance requirement for both the GUI and the documents
it produces. Automated checks supplement, but do not replace, review with
assistive-technology users and accessibility or braille experts.

## GUI acceptance criteria

- Target [WCAG 2.2 AA](https://www.w3.org/TR/WCAG22/).
- Provide semantic landmarks, a logical heading hierarchy, and a skip link.
- Use native buttons, checkboxes, radios, selects, text areas, and disclosure
  widgets with associated labels.
- Support all functionality by keyboard, with visible focus and no traps.
- Use arrow-key navigation for the three layout tabs.
- Announce pipeline and utility status through polite live regions and errors
  through an alert region.
- Maintain text contrast of at least 4.5:1 for normal text and 3:1 for large
  text and meaningful graphical controls.
- Do not communicate filter status by color alone.
- Support 200% zoom, narrow-screen reflow, high contrast, and reduced motion.
- Sandbox rendered previews and keep scripts external and CSP-compliant.

Run the NiceGUI and accessibility regression checks after `uv sync --locked`:

```sh
uv run --locked python -m unittest discover -s gui/tests -v
uv run --locked python -m unittest discover -s tests -v
```

Manually test keyboard-only operation and current versions of NVDA with
Firefox or Chrome, JAWS with Chrome, and VoiceOver with Safari where
available. Test browser zoom at 200% and a narrow viewport.

## Generated-document criteria

Review the output for:

- meaningful heading hierarchy and reading order
- semantic lists, table headers, links, and language metadata
- alternative text for informative images and marked decorative images
- sufficient contrast and the intended large-print font and spacing
- usable page geometry, reference-page numbers, and navigation
- a 14–42 pt baseline (24 pt default), readable font, and sufficient spacing
- a level-1-chapter-only running header and a separate physical footer page number
- pink print-reference-page lines kept distinct from physical PDF page numbers
- full-width striped tables with header rows and yellow figure captions, never
  yellow image fills
- correct list and exercise structure
- braille-specific review when DBT/UEB/EBAE output is intended

A successful Pandoc conversion or green test suite does not certify accessible
or braille-correct output. Inspect the final file in the intended reader and
keep a reviewed copy separate from the source.

## Regression coverage

- `gui/tests/test_app.py` checks validation, loopback security, HTTP behavior,
  NiceGUI landmarks, labels, tab roles, live regions, sandboxing, Latte styles,
  real Pandoc transformations, downloads, and Lua utilities.
- `pandoc/test/smoke_test.sh` checks representative filter transformations.
- `tests/test_template_system.py` checks theme boundaries, DOCX/ODT XML,
  caption/reference-page separation, running content, and LaTeX structure;
  CI compiles the LaTeX fixture with LuaLaTeX.

Add manual accessibility notes to pull requests when interaction or generated
document behavior changes.
