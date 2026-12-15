from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from app.core.theme.palette import Palette
from app.core.widgets.svg_icon import svg_pixmap

VALUE_HEIGHT = 40
VALUE_ICON_SIZE = 18


class ValueRow(QWidget):
    """Field label above a read-only value box (icon + selectable text) and an action button."""

    def __init__(
        self,
        icon_name: str,
        value: str,
        button: QPushButton,
        parent: QWidget | None = None,
    ):
        super().__init__(parent)

        # here place variables used in class
        self._icon_name = icon_name
        self._value = value
        self.button = button

        self._init_view()

    def _init_view(self):
        """Build the field label, the value box and place the action button."""
        column = QVBoxLayout(self)
        column.setContentsMargins(0, 0, 0, 0)
        column.setSpacing(6)

        self.label = QLabel(self)
        self.label.setObjectName("helpFieldLabel")
        column.addWidget(self.label)

        row = QHBoxLayout()
        row.setSpacing(8)

        box = QFrame(self)
        box.setObjectName("helpValueBox")
        box.setFixedHeight(VALUE_HEIGHT)
        box.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        inner = QHBoxLayout(box)
        inner.setContentsMargins(12, 0, 12, 0)
        inner.setSpacing(10)

        self.icon = QLabel(box)
        self.icon.setFixedSize(VALUE_ICON_SIZE, VALUE_ICON_SIZE)

        self.text = QLabel(self._value, box)
        self.text.setObjectName("helpValueText")
        self.text.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.text.setToolTip(self._value)

        inner.addWidget(self.icon)
        inner.addWidget(self.text, 1)
        row.addWidget(box, 1)
        row.addWidget(self.button)
        column.addLayout(row)

    # ui manipulations
    def set_label(self, text: str) -> None:
        """Set the field label above the value box.

        Args:
            text (str): Label in the active language, e.g. "E-mail".
        """
        self.label.setText(text)

    def refresh_icon(self) -> None:
        """Recolour the value icon for the current theme."""
        self.icon.setPixmap(
            svg_pixmap(self._icon_name, Palette.hex("text_secondary"), VALUE_ICON_SIZE)
        )
