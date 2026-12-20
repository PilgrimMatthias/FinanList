from PySide6.QtCore import QObject, Signal
from PySide6.QtGui import QColor

from .design_tokens import COLORS

_LEGACY_KEYS = {
    # Operation types
    "income_text": "income",
    "income_pill_bg": "income-tint",
    "income_pill_text": "income",
    "expense_text": "expense",
    "expense_pill_bg": "expense-tint",
    "expense_pill_text": "expense",
    "saving_text": "savings",
    "saving_pill_bg": "savings-tint",
    "saving_pill_text": "savings",
    "investment_text": "investment",
    "investment_pill_bg": "investment-tint",
    "investment_pill_text": "investment",
    "warning": "warning",
    # Toggle (ActiveToggleDelegate, ToggleSwitch)
    "toggle_on": "primary",
    "toggle_off": "border-control",
    "toggle_knob": "on-primary",
    # Checkbox (CheckboxDelegate)
    "checkbox_border": "border-control",
    "checkbox_border_hover": "primary",
    "checkbox_fill": "primary",
    "checkbox_check": "on-primary",
    # Text, for delegates painting their own strings
    "text_primary": "ink",
    "text_secondary": "ink-muted",
    "text_muted": "ink-subtle",
    "text_disabled": "ink-disabled",
    "danger": "expense",
    # Surfaces, for delegates painting their own backgrounds
    "surface": "surface",
    "surface_alt": "surface-sunken",
    "border": "border",
    "separator": "border",
    # Accent (now the primary green)
    "accent": "primary",
    "accent_strong": "primary-pressed",
    # Icons (SvgIcon / LogoWidget {{ICON_COLOR}})
    "icon": "ink",
    "icon_muted": "ink-muted",
    # Fallbacks for missing data
    "category_fallback": "border-control",
    # Analysis charts (QtCharts is painted, so QSS cannot reach it)
    "chart_expense": "chart-expense",
    "chart_income": "chart-income",
    "chart_saving": "chart-savings",
    "chart_investment": "chart-investment",
    "chart_estimate": "chart-estimate",
    "chart_estimate_border": "primary",
    "chart_floor": "chart-floor",
    "chart_balance": "chart-line",
    "chart_grid": "chart-grid",
    "estimate_text": "ink-muted",
    # Importer (invalid cells, painted by ImporterCellDelegate)
    "invalid_cell_bg": "expense-tint",
    "invalid_cell_border": "expense",
    "invalid_text": "expense",
    # Logo (LogoWidget {{ACCENT_COLOR}} / {{OUTLINE_COLOR}})
    "logo_accent": "sage",
    "logo_outline": "ink",
}

# In dark mode the "strong" accent is the lighter mint, as before.
_THEME_OVERRIDES = {"dark": {"accent_strong": "primary-hover"}}


def _build(theme: str) -> dict[str, str]:
    tokens = COLORS[theme]
    table = {name.replace("-", "_"): value for name, value in tokens.items()}
    mapping = {**_LEGACY_KEYS, **_THEME_OVERRIDES.get(theme, {})}
    table.update({key: tokens[token] for key, token in mapping.items()})
    return table


LIGHT = _build("light")
DARK = _build("dark")


class _PaletteSignals(QObject):
    changed = Signal(str)


palette_signals = _PaletteSignals()


class Palette:
    """Theme-aware colour lookup."""

    _theme: str = "light"
    _cache: dict[str, QColor] = {}

    @classmethod
    def set_theme(cls, theme: str) -> None:
        """Rebuild the cache for the given theme. Call before the repaint."""
        cls._theme = "dark" if theme == "dark" else "light"
        source = DARK if cls._theme == "dark" else LIGHT
        cls._cache = {k: QColor(v) for k, v in source.items()}
        palette_signals.changed.emit(cls._theme)

    @classmethod
    def theme(cls) -> str:
        return cls._theme

    @classmethod
    def color(cls, key: str) -> QColor:
        """QColor for a palette key. Raises KeyError on an unknown key"""
        return cls._cache[key]

    @classmethod
    def hex(cls, key: str) -> str:
        """Hex string, for SVG {{ICON_COLOR}} substitution and stylesheet strings."""
        return cls._cache[key].name()

    @classmethod
    def operation(cls, operation_type, variant: str = "text") -> QColor:
        """Colour for an OperationType.

        variant: "text" | "pill_bg" | "pill_text"
        """
        return cls._cache[f"{operation_type.lower()}_{variant}"]

    @classmethod
    def operation_hex(cls, operation_type, variant: str = "text") -> str:
        return cls.operation(operation_type, variant).name()


Palette.set_theme("light")
