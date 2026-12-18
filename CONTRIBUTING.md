# Contributing

Thank you for contributing to Large Print Text. Contributions should preserve
accessibility, keep transformations reviewable, and include regression tests.

## Development setup

Requirements:

- Python 3.10+ for the local GUI and its tests (CI uses Python 3.12; see
  `pyproject.toml` for the declared version range)
- [Pandoc 3.15 or newer](https://pandoc.org/install.html) with Lua support;
  CI installs the official Pandoc 3.15 binary
- NiceGUI 3.19.0 from `pyproject.toml` and `uv.lock`
- A POSIX shell for the Pandoc smoke-test script

From the repository root, install the locked dependencies and start the
application:

```sh
uv sync --locked
uv run --locked python gui/app.py
```

Open `http://127.0.0.1:8765/`. The server refuses non-loopback bind addresses.

Run all checks:

```sh
bash pandoc/test/smoke_test.sh
uv run --locked python -m unittest discover -s gui/tests -v
uv run --locked python -m unittest discover -s tests -v
```

LuaLaTeX is required only for the optional local PDF compile check; CI performs
that compile in the `latex-template` job.

For a documentation build, install the docs group and run Zensical:

```sh
uv sync --locked --group docs
uv run --locked zensical build --clean
```

The GUI tests use NiceGUI's FastAPI test client and include real Pandoc
integration tests when `PANDOC` or `pandoc` is available.

If Pandoc is installed in a non-standard location, set `PANDOC` to its
executable path before running the tests. After changing dependencies, run
`uv lock` and commit both `pyproject.toml` and `uv.lock`.

## Branch and pull request workflow

1. Create a task branch from the current default branch.
2. Keep each change focused and preserve unrelated work.
3. Add or update tests for behavior changes.
4. Update README, documentation, changelog, and security guidance when the
   change affects users or deployment.
5. Open a draft pull request and request review when it is ready.

See [CODE_STYLE.md](CODE_STYLE.md) for formatting and implementation conventions.

## Lua filters and modules

- Keep each transformation in an individual file under `pandoc/filters/` or
  `pandoc/lua/`.
- Use the existing filter registry in `gui/core.py` when adding a GUI-enabled
  filter.
- Preserve documented defaults. GUI-only options must be allowlisted and must
  not permit arbitrary environment variables or shell commands.
- Document AST limitations rather than replacing unsupported operations with
  no-op functions.
- Add fixtures under `pandoc/test/`, API/integration coverage under
  `gui/tests/`, and template package/render coverage under `tests/`.
- Keep `templates/theme.json` as the shared default and document any optional
  `base.docx`, `base.odt`, `base.sty`, or `base.tex` editing workflow.

## Accessibility

GUI changes must remain keyboard operable and use semantic HTML controls,
visible focus, associated labels, status live regions, sufficient contrast,
and reflow at narrow widths. Generated-document changes must consider heading
structure, lists, tables, alternative text, reading order, contrast, and
large-print presentation.

Run the NiceGUI and accessibility regression tests and perform manual keyboard
and screen-reader review for interaction changes. See
[docs/ACCESSIBILITY.md](docs/ACCESSIBILITY.md).

## Documentation and security

Update the relevant documentation when adding features or changing commands.
Read [SECURITY.md](SECURITY.md) before changing the server, file handling, or
subprocess behavior. Add an entry to [CHANGELOG.md](CHANGELOG.md) for user-
facing changes.
