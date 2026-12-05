from PySide6.QtCore import Qt, QRect
from PySide6.QtGui import QPainter, QPen, QFont, QColor
from PySide6.QtWidgets import QHeaderView

from app.core.theme.palette import Palette


class RowHeaderView(QHeaderView):
    """Vertical header with row numbers. Painted manually because theme QSS for
    QHeaderView::section would hide red (invalid) and selected row states."""

    def __init__(self, parent=None):
        super().__init__(Qt.Vertical, parent)

        self.setObjectName("importerRowHeader")
        self.setSectionsClickable(True)
        self.setHighlightSections(True)
        self.setDefaultAlignment(Qt.AlignCenter)

    def paintSection(self, painter: QPainter, rect: QRect, section: int):
        if not rect.isValid():
            return

        painter.save()

        model = self.model()
        background = model.headerData(section, Qt.Vertical, Qt.BackgroundRole)
        foreground = model.headerData(section, Qt.Vertical, Qt.ForegroundRole)
        font = model.headerData(section, Qt.Vertical, Qt.FontRole)
        text = model.headerData(section, Qt.Vertical, Qt.DisplayRole) or ""

        is_selected = (
            self.selectionModel() is not None
            and self.selectionModel().isRowSelected(section, self.rootIndex())
        )

        # Background
        if background is not None:
            painter.fillRect(rect, background)
        elif is_selected:
            selected = QColor(Palette.color("accent"))
            selected.setAlpha(70)
            painter.fillRect(rect, Palette.color("surface_alt"))
            painter.fillRect(rect, selected)
        else:
            painter.fillRect(rect, Palette.color("surface_alt"))

        # Borders
        painter.setPen(QPen(Palette.color("border"), 1))
        painter.drawLine(rect.topRight(), rect.bottomRight())
        painter.setPen(QPen(Palette.color("separator"), 1))
        painter.drawLine(rect.bottomLeft(), rect.bottomRight())

        # Text
        # Keep header size (set in px by zoom), take only weight from model
        text_font = QFont(self.font())
        text_font.setBold(is_selected or (font is not None and font.bold()))
        painter.setFont(text_font)

        if foreground is not None:
            painter.setPen(foreground)
        elif is_selected:
            painter.setPen(Palette.color("accent_strong"))
        else:
            painter.setPen(Palette.color("text_secondary"))
        painter.drawText(rect, Qt.AlignCenter, text)

        painter.restore()
