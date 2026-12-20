"""Build light.qss / dark.qss and the themed SVG icons from design_tokens.py."""

from __future__ import annotations

import importlib.util
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
TEMPLATE = HERE / "theme.qss.template"
SVG_OUT = HERE.parent.parent.parent / "assets" / "svg"  # behind the "svg:" search path
PLACEHOLDER = re.compile(r"\{\{([A-Za-z0-9_-]+)\}\}")


def _load_tokens():
    # Loaded by path so this script runs without importing PySide6.
    spec = importlib.util.spec_from_file_location(
        "design_tokens", HERE / "design_tokens.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.COLORS


def _rgba(hex_color: str, alpha: float) -> str:
    h = hex_color.lstrip("#")
    r, g, b = (int(h[i : i + 2], 16) for i in (0, 2, 4))
    return f"rgba({r}, {g}, {b}, {alpha})"


def theme_values(theme: str, colors: dict[str, str]) -> dict[str, str]:
    values = dict(colors)
    values.update(
        {
            "THEME": theme,
            "THEME_NAME": theme.upper(),
            # visible focus edge on a filled primary button
            "focus-ring": colors["ink"],
            "on-primary-75": _rgba(colors["on-primary"], 0.75),
            "on-primary-50": _rgba(colors["on-primary"], 0.5),
            "on-primary-25": _rgba(colors["on-primary"], 0.25),
        }
    )
    return values


def render(theme: str, colors: dict[str, str]) -> str:
    values = theme_values(theme, colors)

    def sub(match: re.Match) -> str:
        key = match.group(1)
        if key not in values:
            raise KeyError(f"theme.qss.template uses unknown token {key!r}")
        return values[key]

    return PLACEHOLDER.sub(sub, TEMPLATE.read_text(encoding="utf-8"))


def icons(c: dict[str, str]) -> dict[str, str]:
    def chevron(path: str) -> str:
        return (
            '<svg xmlns="http://www.w3.org/2000/svg" width="14" height="14" viewBox="0 0 14 14">'
            f'<path d="{path}" fill="none" stroke="{c["ink-muted"]}" stroke-width="2" '
            'stroke-linecap="round" stroke-linejoin="round"/></svg>'
        )

    tick = (
        '<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 16 16">'
        f'<path d="M3.8 8.4l2.6 2.6 5.8-6" fill="none" stroke="{c["on-primary"]}" stroke-width="2.2" '
        'stroke-linecap="round" stroke-linejoin="round"/></svg>'
    )
    return {
        "down_arrow": chevron("M3 5.5l4 4 4-4"),
        "up_arrow": chevron("M3 8.5l4-4 4 4"),
        "check_icon": tick,
    }


def main() -> None:
    colors = _load_tokens()
    SVG_OUT.mkdir(exist_ok=True)
    for theme, palette in colors.items():
        (HERE / f"{theme}.qss").write_text(render(theme, palette), encoding="utf-8")
        for name, svg in icons(palette).items():
            (SVG_OUT / f"{name}_{theme}.svg").write_text(svg, encoding="utf-8")
        print(f"{theme}.qss + icons written")


if __name__ == "__main__":
    main()
