from __future__ import annotations

import json
import re
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE_DIR = ROOT / "templates"
DEFAULT_THEME_PATH = TEMPLATE_DIR / "theme.json"
DEFAULT_FONT_SIZE = 24
MIN_FONT_SIZE = 14
MAX_FONT_SIZE = 42


class ThemeError(ValueError):
    pass


@dataclass(frozen=True)
class Theme:
    name: str
    base_font_pt: int
    font_family: str
    font_families: tuple[str, ...]
    page_width_in: float
    page_height_in: float
    margin_in: float
    colors: dict[str, str]
    scale: dict[str, float]

    @property
    def content_width_in(self) -> float:
        return self.page_width_in - (2 * self.margin_in)

    def font_size(self, role: str = "body") -> int:
        if role not in self.scale:
            raise ThemeError(f"unknown font role: {role}")
        value = self.base_font_pt * self.scale[role]
        return max(MIN_FONT_SIZE, int(value + 0.5))


def validate_font_size(value: Any) -> int:
    if isinstance(value, bool):
        raise ThemeError("font size must be an integer from 14 to 42")
    if isinstance(value, float) and not value.is_integer():
        raise ThemeError("font size must be an integer from 14 to 42")
    try:
        size = int(value)
    except (TypeError, ValueError) as error:
        raise ThemeError("font size must be an integer from 14 to 42") from error
    if not MIN_FONT_SIZE <= size <= MAX_FONT_SIZE:
        raise ThemeError("font size must be an integer from 14 to 42")
    return size


def validate_font_family(value: Any, families: tuple[str, ...]) -> str:
    if not isinstance(value, str) or value not in families:
        raise ThemeError("font family is not supported")
    return value


def _color(value: Any, name: str) -> str:
    if not isinstance(value, str) or not re.fullmatch(r"#[0-9A-Fa-f]{6}", value):
        raise ThemeError(f"{name} must be a six-digit hex color")
    return value.upper()


def _number(value: Any, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or value <= 0:
        raise ThemeError(f"{name} must be a positive number")
    return float(value)


def parse_theme(raw: dict[str, Any]) -> Theme:
    if not isinstance(raw, dict):
        raise ThemeError("theme must be an object")
    try:
        families = tuple(raw["font_families"])
        if not families or any(not isinstance(item, str) or not item for item in families):
            raise ThemeError("font_families must be a non-empty list of names")
        font_family = validate_font_family(raw["font_family"], families)
        base_font_pt = validate_font_size(raw["base_font_pt"])
        page = raw["page"]
        colors = raw["colors"]
        scale = raw["scale"]
        if not isinstance(page, dict) or not isinstance(colors, dict) or not isinstance(scale, dict):
            raise ThemeError("page, colors, and scale must be objects")
        required_colors = {"text", "reference_pink", "caption_yellow", "table_stripe"}
        if set(colors) != required_colors:
            raise ThemeError("colors contains an unsupported setting")
        required_scale = {"body", "heading1", "heading2", "heading3", "caption", "reference_page"}
        if set(scale) != required_scale:
            raise ThemeError("scale contains an unsupported setting")
        parsed_scale = {}
        for role, value in scale.items():
            if isinstance(value, bool) or not isinstance(value, (int, float)) or value <= 0:
                raise ThemeError("scale values must be positive numbers")
            parsed_scale[role] = float(value)
        return Theme(
            name=str(raw["name"]),
            base_font_pt=base_font_pt,
            font_family=font_family,
            font_families=families,
            page_width_in=_number(page["width_in"], "page width"),
            page_height_in=_number(page["height_in"], "page height"),
            margin_in=_number(page["margin_in"], "page margin"),
            colors={key: _color(value, key) for key, value in colors.items()},
            scale=parsed_scale,
        )
    except KeyError as error:
        raise ThemeError(f"theme is missing setting: {error.args[0]}") from error


def load_theme(path: Path = DEFAULT_THEME_PATH) -> Theme:
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ThemeError(f"could not read theme: {path}") from error
    return parse_theme(raw)


def resolve_theme(
    font_size: Any = None,
    font_family: str | None = None,
    path: Path = DEFAULT_THEME_PATH,
) -> Theme:
    theme = load_theme(path)
    changes = {}
    if font_size is not None:
        changes["base_font_pt"] = validate_font_size(font_size)
    if font_family is not None:
        changes["font_family"] = validate_font_family(font_family, theme.font_families)
    return replace(theme, **changes) if changes else theme


def theme_data(theme: Theme) -> dict[str, Any]:
    return {
        "name": theme.name,
        "base_font_pt": theme.base_font_pt,
        "font_family": theme.font_family,
        "font_families": list(theme.font_families),
        "page": {
            "width_in": theme.page_width_in,
            "height_in": theme.page_height_in,
            "margin_in": theme.margin_in,
        },
        "colors": dict(theme.colors),
        "scale": dict(theme.scale),
    }


def write_theme(theme: Theme, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(theme_data(theme), indent=2) + "\n", encoding="utf-8")
    return path


def points_to_twips(value: float) -> int:
    return int(value * 20 + 0.5)


def points_to_half_points(value: float) -> int:
    return int(value * 2 + 0.5)


def inches_to_twips(value: float) -> int:
    return int(value * 1440 + 0.5)
