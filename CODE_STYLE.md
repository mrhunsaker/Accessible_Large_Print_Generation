# Code style

Consistency and accessibility are more important than introducing a new
formatter or dependency. [`.editorconfig`](.editorconfig) defines the baseline
for editors that support it.

## General

- Use UTF-8, LF line endings, and a final newline.
- Keep changes focused and follow the surrounding file's conventions.
- Do not add caches, credentials, or unrelated formatting churn. The documented
  files under `templates/` are intentional editable template artifacts.
- Use descriptive names and keep functions small enough to review and test.
- Document behavior and limitations in Markdown or meaningful docstrings,
  not through commented-out code.

## Python

- Target Python 3.10+ and pin NiceGUI in `pyproject.toml` and `uv.lock`.
- Use four-space indentation, type hints for public helpers where useful, and
  explicit error handling.
- Follow PEP 8 naming: `snake_case` functions and variables, `CamelCase`
  classes, and constant uppercase names.
- Use argument arrays for subprocesses and never interpolate user input into
  a shell command.
- Run `uv run --locked python -m unittest discover -s gui/tests -v` and
  `uv run --locked python -m unittest discover -s tests -v` after backend or
  template changes.
- Keep template theme values in `templates/theme.json`; use the standard
  library only for the template package and preserve Python 3.10 compatibility.

## Lua

- Use two-space indentation in new Lua files. Preserve the four-space style of
  older filter files when editing them rather than reformatting unrelated code.
- Keep filters independent and preserve existing default behavior.
- Use Pandoc's AST APIs rather than word-processor object models.
- Validate environment options at the backend boundary; do not execute
  user-provided Lua or shell code.
- Add regression coverage for text and AST transformations.

## NiceGUI, HTML, and CSS

- Use two-space indentation in `gui/latte.css` and semantic NiceGUI controls.
- Use semantic landmarks, native controls, associated labels, ARIA relationships,
  and keyboard-operable tabs and disclosure widgets.
- Keep custom theme and accessibility styles in `gui/latte.css`; do not add
  inline scripts or `eval`-based code.
- Use text values for untrusted text and sandbox rendered previews.
- Maintain visible focus, WCAG AA contrast, reflow, and reduced-motion support.
- Run the NiceGUI and accessibility regression tests after UI changes.

## Shell and Markdown

- Use `set -euo pipefail` in Bash scripts and quote file expansions.
- Keep Markdown readable with concise sections and descriptive links.
- Update README, docs, changelog, and security guidance for user-facing
  changes.
