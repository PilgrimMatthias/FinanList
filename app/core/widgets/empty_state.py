from PySide6.QtCore import Qt, QRectF
from PySide6.QtGui import QPainter, QPen
from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

from app.core.theme.palette import Palette, palette_signals


class _EmptyStateIcon(QWidget):
    """48px mint circle with a primary line glyph (a clock-like ring)."""

    SIZE = 48

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(self.SIZE, self.SIZE)
        palette_signals.changed.connect(lambda _theme: self.update())

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(Palette.color("mint_100"))
        p.drawEllipse(0, 0, self.SIZE, self.SIZE)

        pen = QPen(Palette.color("primary"), 2)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        p.setPen(pen)
        p.setBrush(Qt.BrushStyle.NoBrush)
        c = self.SIZE / 2
        r = 9
        p.drawEllipse(QRectF(c - r, c - r, 2 * r, 2 * r))
        p.drawLine(int(c), int(c), int(c), int(c - r + 3))
        p.drawLine(int(c), int(c), int(c + 5), int(c + 3))
        p.end()


class EmptyState(QWidget):
    """Design-system EmptyState: mint circle, one headline, one hint."""

    def __init__(self, headline: str, hint: str = "", parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(8)

        self.icon = _EmptyStateIcon(self)

        self.headline_label = QLabel(headline, self)
        self.headline_label.setObjectName("emptyStateTitle")
        self.headline_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.hint_label = QLabel(hint, self)
        self.hint_label.setObjectName("emptyStateHint")
        self.hint_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.hint_label.setWordWrap(True)
        self.hint_label.setVisible(bool(hint))

        layout.addStretch()
        layout.addWidget(self.icon, alignment=Qt.AlignmentFlag.AlignHCenter)
        layout.addWidget(self.headline_label)
        layout.addWidget(self.hint_label)
        layout.addStretch()

    # ui manipulations
    def set_texts(self, headline: str, hint: str = "") -> None:
        """Set the headline and the hint.

        Args:
            headline (str): Headline text.
            hint (str, optional): Hint under the headline; hidden when empty.
        """
        self.headline_label.setText(headline)
        self.hint_label.setText(hint)
        self.hint_label.setVisible(bool(hint))
