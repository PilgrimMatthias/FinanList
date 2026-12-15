from PySide6.QtGui import QPainter, QColor, QBrush, QPen
from PySide6.QtCore import Qt


from PySide6.QtWidgets import (
    QHBoxLayout,
    QWidget,
    QLabel,
    QVBoxLayout,
    QColorDialog,
)

from .buttons import PushButton
from app.core.localization import Retranslatable
from app.core.theme.palette import Palette


class ColorCircle(QWidget):
    """
    Circle label with specified color inside

    Args:
        QWidget (_type_): _description_
    """

    def __init__(self, color: str | None = None, size: int = 28, parent=None):
        super().__init__(parent)
        self.setFixedSize(size, size)
        self._color = QColor(color or Palette.hex("category_fallback"))

    def set_color(self, color: str):
        self._color = QColor(color)
        self.update()  # triggers repaint

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setBrush(QBrush(self._color))
        painter.setPen(QPen(QColor(self._color), 1))
        painter.drawEllipse(1, 1, self.width() - 2, self.height() - 2)


class ColorPicker(Retranslatable, QWidget):
    def __init__(
        self, parent=None, text: str | None = None, default_color: str | None = None
    ):
        super().__init__()

        # New categories start on the first design-system category swatch
        self.color = Palette.hex("cat_green")

        if default_color is not None:
            self.color = default_color

        self.widget_layout = QVBoxLayout(self)
        self.widget_layout.setContentsMargins(0, 5, 0, 5)
        self.widget_layout.setSpacing(0)

        self.label = QLabel(self)
        self.label.setObjectName("inputLabel")

        if text is not None:
            self.label.setText(text)

        self.color_widget = QWidget()
        self.color_layout = QHBoxLayout(self.color_widget)
        self.color_layout.setSpacing(10)

        self.color_circle = ColorCircle(parent=self, color=self.color, size=30)

        self.color_name_label = QLabel(self)
        self.color_name_label.setText(self.color)
        self.color_name_label.setFixedHeight(30)
        self.color_name_label.setObjectName("inputSubLabel")

        self.pick_btn = PushButton(
            width=120,
            height=30,
            alternate_look=True,
            on_click=self._open_color_picker,
        )

        self.color_layout.addWidget(self.color_circle)
        self.color_layout.addWidget(self.color_name_label)
        self.color_layout.addWidget(self.pick_btn)
        self.color_layout.addStretch()

        self.widget_layout.addWidget(self.label)
        self.widget_layout.addWidget(self.color_widget)

        self.retranslate_ui()

    # ui manipulations
    def retranslate_ui(self) -> None:
        """Set the pick button text in the active language."""
        self.pick_btn.setText(self.tr("Pick color"))

    def set_label(self, text: str | None) -> None:
        """Set the label above the picker.

        Args:
            text (str | None): Label text.
        """
        self.label.setText(text or "")

    def _set_color(self, color: str):
        self.color = color
        self.color_circle.set_color(color)
        self.color_name_label.setText(color)

    def _open_color_picker(self):
        picker = QColorDialog(self)
        if self.color:
            picker.setCurrentColor(QColor(self.color))

        if picker.exec_():
            self._set_color(picker.currentColor().name())

    def get_color(self):
        return self.color

    def is_filled(self):
        return False if self.color is None or self.color == "" else True
