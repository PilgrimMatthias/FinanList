from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QVBoxLayout,
    QWidget,
)

from app.config import APP_ICON_DIR
from app.core.localization import Retranslatable
from app.core.theme.palette import Palette, palette_signals
from app.core.widgets.svg_icon import svg_pixmap

PANEL_WIDTH, PANEL_HEIGHT = 560, 340
LOGO_SIZE = 52
BADGE_SIZE = 36
FEATURE_ICON_SIZE = 18

# Card icons (assets/svg/icons), in card order; the texts are set in retranslate_ui
FEATURE_ICONS = ["feature_track", "feature_recurring", "feature_trends", "feature_forecast"]


def _label(object_name: str, wrap: bool = False) -> QLabel:
    """Create an empty label with an objectName for QSS.

    Args:
        object_name (str): QSS object name.
        wrap (bool): Whether the text word-wraps.

    Returns:
        QLabel: The label.
    """
    label = QLabel()
    label.setObjectName(object_name)
    label.setWordWrap(wrap)
    return label


class _FeatureCard(QFrame):
    """One feature card: round icon badge, bold title and a short text."""

    def __init__(self, icon_name: str, parent: QWidget | None = None):
        super().__init__(parent)

        self._icon_name = icon_name

        self._init_view()

    def _init_view(self):
        """Build the badge and the two text lines."""
        self.setObjectName("welcomeFeatureCard")

        row = QHBoxLayout(self)
        row.setContentsMargins(14, 14, 14, 14)
        row.setSpacing(12)

        self.badge = QLabel(self)
        self.badge.setObjectName("welcomeFeatureIcon")
        self.badge.setFixedSize(BADGE_SIZE, BADGE_SIZE)
        self.badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        row.addWidget(self.badge, 0, Qt.AlignmentFlag.AlignTop)

        column = QVBoxLayout()
        column.setSpacing(2)
        self.title = _label("welcomeFeatureTitle", wrap=True)
        self.text = _label("welcomeFeatureText", wrap=True)
        column.addWidget(self.title)
        column.addWidget(self.text)
        column.addStretch()
        row.addLayout(column, 1)

    # ui manipulations
    def set_texts(self, title: str, text: str) -> None:
        """Set the card title and text.

        Args:
            title (str): Card title in the active language.
            text (str): Card text in the active language.
        """
        self.title.setText(title)
        self.text.setText(text)

    def refresh_icon(self) -> None:
        """Recolour the icon for the current theme."""
        self.badge.setPixmap(
            svg_pixmap(self._icon_name, Palette.hex("accent"), FEATURE_ICON_SIZE)
        )


class WelcomeIntroPanel(Retranslatable, QFrame):
    """Left side of the first welcome step: app icon, name, tagline and four feature cards.

    Built from widgets instead of a screenshot, so it follows the theme and language.
    """

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)

        self.cards: list[_FeatureCard] = []

        self._init_view()

        self.retranslate_ui()
        self._refresh_colors()
        palette_signals.changed.connect(self._on_theme_changed)

    def _init_view(self):
        """Build the brand row and the 2 x 2 grid of feature cards."""
        self.setObjectName("welcomeIntroPanel")
        self.setFixedSize(PANEL_WIDTH, PANEL_HEIGHT)

        root = QVBoxLayout(self)
        root.setContentsMargins(20, 20, 20, 20)
        root.setSpacing(16)

        # Brand row: icon, wordmark and tagline
        brand = QHBoxLayout()
        brand.setSpacing(14)
        self.logo = QLabel(self)
        self.logo.setObjectName("welcomeIntroLogo")
        self.logo.setFixedSize(LOGO_SIZE, LOGO_SIZE)
        brand.addWidget(self.logo)

        names = QVBoxLayout()
        names.setSpacing(0)
        self.wordmark = _label("welcomeIntroWordmark")
        self.wordmark.setTextFormat(Qt.TextFormat.RichText)
        self.tagline = _label("welcomeIntroTagline")
        names.addWidget(self.wordmark)
        names.addWidget(self.tagline)
        brand.addLayout(names, 1)
        root.addLayout(brand)

        # Feature cards, 2 x 2
        grid = QGridLayout()
        grid.setHorizontalSpacing(12)
        grid.setVerticalSpacing(12)
        for index, icon_name in enumerate(FEATURE_ICONS):
            card = _FeatureCard(icon_name, self)
            self.cards.append(card)
            grid.addWidget(card, index // 2, index % 2)
        grid.setColumnStretch(0, 1)
        grid.setColumnStretch(1, 1)
        root.addLayout(grid, 1)

    # ui manipulations
    def retranslate_ui(self) -> None:
        """Set the tagline and card texts in the active language."""
        self.tagline.setText(self.tr("Personal finance, made simple"))
        texts = [
            (self.tr("Track every operation"), self.tr("Incomes, expensse, savings and investments.")),
            (self.tr("Never miss a payment"), self.tr("Recurring bills tell you when they're due.")),
            (self.tr("See where money goes"), self.tr("Trends and categories, month by month.")),
            (self.tr("Plan ahead"), self.tr("Your balance forecast up to 12 months out.")),
        ]
        for card, (title, text) in zip(self.cards, texts):
            card.set_texts(title, text)

    def showEvent(self, event) -> None:
        """Redraw the logo once the screen's pixel ratio is known."""
        super().showEvent(event)
        self._load_logo()

    # helpers
    def _refresh_colors(self) -> None:
        """Recolour the wordmark and the card icons for the current theme."""
        # "Finan" in ink, "List" in primary: QSS can't colour half a label
        self.wordmark.setText(
            f'Finan<span style="color:{Palette.hex("accent")}">List</span>'
        )
        for card in self.cards:
            card.refresh_icon()
        self._load_logo()

    def _load_logo(self) -> None:
        """Show the app icon, sharp at the current pixel ratio."""
        icon = QIcon()
        for size in (64, 128, 256):
            icon.addFile(str(APP_ICON_DIR / f"icon-{size}.png"), QSize(size, size))
        ratio = self.devicePixelRatioF()
        self.logo.setPixmap(icon.pixmap(QSize(LOGO_SIZE, LOGO_SIZE), ratio))

    def _on_theme_changed(self, _theme: str) -> None:
        """Recolour after a theme switch.

        Args:
            _theme (str): New theme name (unused).
        """
        self._refresh_colors()
