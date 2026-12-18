from __future__ import annotations

import argparse
from pathlib import Path

from template_system.render import generate_templates, render_file
from template_system.theme import ROOT, ThemeError, resolve_theme, write_theme


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate and render accessible large-print templates")
    subparsers = parser.add_subparsers(dest="command", required=True)
    generate = subparsers.add_parser("generate", help="generate editable base templates")
    generate.add_argument("--output-dir", type=Path, default=ROOT / "templates")
    generate.add_argument("--font-size", type=int)
    generate.add_argument("--font-family")
    render = subparsers.add_parser("render", help="render Markdown with a template")
    render.add_argument("input", type=Path)
    render.add_argument("output", type=Path)
    render.add_argument("--format", choices=("odt", "docx", "latex"), required=True)
    render.add_argument("--font-size", type=int)
    render.add_argument("--font-family")
    render.add_argument("--lua-filter", action="append", type=Path, default=[])
    args = parser.parse_args()
    try:
        theme = resolve_theme(args.font_size, args.font_family)
        if args.command == "generate":
            write_theme(theme, args.output_dir / "theme.json")
            generated = generate_templates(theme, args.output_dir)
            for name, path in generated.items():
                print(f"{name}: {path}")
        else:
            filters = [path.resolve() for path in args.lua_filter]
            render_file(args.input, args.output, args.format, theme, filters)
            print(args.output)
    except (OSError, RuntimeError, ThemeError, ValueError) as error:
        parser.exit(1, f"error: {error}\n")


if __name__ == "__main__":
    main()
