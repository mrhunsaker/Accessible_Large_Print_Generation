# Preview the documentation locally

The site uses a MkDocs-compatible `mkdocs.yml` configuration and the [Zensical](https://zensical.org/) documentation builder with the [Catppuccin Zensical theme](https://pypi.org/project/catppuccin-zensical/).

## Prerequisite

Install [uv](https://docs.astral.sh/uv/) and use Python 3.10 or newer.

## Start the local preview

From the repository root, run:

```bash
uv sync --locked --group docs
uv run --locked zensical serve
```

Open the local address printed by the command. The server rebuilds the site as you edit Markdown files in `docs/`.

## Build the site

```bash
uv sync --locked --group docs
uv run --locked zensical build --clean
```

The generated site is written to `site/`.

These commands use the locked `docs` dependency group from `pyproject.toml`
and `uv.lock`.
