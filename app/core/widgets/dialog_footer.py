from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout, QVBoxLayout, QWidget

from .line_frames import HLine

FOOTER_BUTTON_HEIGHT = 30  # control-lg


class DialogFooter(QWidget):
    """Dialog footer: full-width 1px rule, then right-aligned actions.

    Put the primary action last (rightmost). Add it to the dialog's outer
    layout with zero side margins so the rule runs edge to edge.
    """

    def __init__(self, *buttons, parent=None, margins=(24, 15, 24, 15)):
        super().__init__(parent)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        outer.addWidget(HLine())

        row = QWidget(self)
        self.buttons_layout = QHBoxLayout(row)
        self.buttons_layout.setContentsMargins(*margins)
        self.buttons_layout.setSpacing(12)
        self.buttons_layout.addStretch()
        for button in buttons:
            self.add_button(button)
        outer.addWidget(row)

    def add_button(self, button):
        if hasattr(button, "setFixedHeight"):
            button.setFixedHeight(FOOTER_BUTTON_HEIGHT)
        self.buttons_layout.addWidget(button, alignment=Qt.AlignmentFlag.AlignRight)
