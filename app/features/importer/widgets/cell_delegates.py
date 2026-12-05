from typing import Callable

from PySide6.QtCore import Qt, QRect, QRectF, QModelIndex, QEvent, QDate, QTimer, QPoint, QPointF
from shiboken6 import isValid
from PySide6.QtGui import QPainter, QPen, QPixmap, QColor, QMouseEvent
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import (
    QStyledItemDelegate,
    QStyleOptionViewItem,
    QStyle,
    QLineEdit,
    QComboBox,
    QCompleter,
    QDateEdit,
    QApplication,
)

from app.config import DOWN_ARROW_ICON
from app.core.theme.palette import Palette
from ..service import ImporterService
from .importer_table import INVALID_ROLE, PLACEHOLDER_ROLE

CELL_PADDING = 8
CHEVRON_SIZE = 12


def press_arrow(editor):
    """
    Send mouse press to editor's drop-down arrow (right edge) - opens combo list /
    date calendar exactly as user click does. No release is sent: the user's click is
    already released and an extra release would pick the list item under the cursor.

    Args:
        editor (QWidget): QComboBox or QDateEdit editor.
    """
    pos = QPointF(editor.width() - 6, editor.height() / 2)
    global_pos = QPointF(editor.mapToGlobal(pos.toPoint()))
    event = QMouseEvent(
        QEvent.MouseButtonPress, pos, global_pos, Qt.LeftButton, Qt.LeftButton, Qt.NoModifier
    )
    QApplication.sendEvent(editor, event)


class ComboEditor(QComboBox):
    """Editable combo used as cell editor. Remembers if its list was opened, so value
    picked from the list can be committed immediately (typed values commit on Enter)."""

    def __init__(self, parent=None):
        super().__init__(parent)

        self.list_opened = False

    def showPopup(self):
        self.list_opened = True
        super().showPopup()


class ImporterCellDelegate(QStyledItemDelegate):
    """Paints importer cell (with invalid state) and edits it with plain line edit."""

    def __init__(self, parent=None, show_chevron: bool = False):
        """
        Args:
            parent (QObject, optional): parent. Defaults to None.
            show_chevron (bool, optional): paint drop-down chevron in cell. Defaults to False.
        """
        super().__init__(parent)

        self.show_chevron = show_chevron
        self._chevron_cache: dict[str, QPixmap] = {}

    # painting
    def paint(self, painter: QPainter, option: QStyleOptionViewItem, index: QModelIndex):
        painter.save()

        rect = option.rect
        is_invalid = bool(index.data(INVALID_ROLE))
        is_selected = bool(option.state & QStyle.State_Selected)
        is_hover = bool(option.state & QStyle.State_MouseOver)

        # Background
        if is_invalid:
            painter.fillRect(rect, Palette.color("invalid_cell_bg"))
        elif is_selected:
            selected = QColor(Palette.color("accent"))
            selected.setAlpha(40)
            painter.fillRect(rect, selected)
        elif is_hover:
            painter.fillRect(rect, Palette.color("surface_alt"))
        else:
            painter.fillRect(rect, Palette.color("surface"))

        # Grid
        painter.setPen(QPen(Palette.color("separator"), 1))
        painter.drawLine(rect.bottomLeft(), rect.bottomRight())
        painter.drawLine(rect.topRight(), rect.bottomRight())

        # Invalid border
        if is_invalid:
            painter.setPen(QPen(Palette.color("invalid_cell_border"), 1))
            painter.drawRect(rect.adjusted(0, 0, -1, -1))

        # Focus
        if option.state & QStyle.State_HasFocus:
            painter.setPen(QPen(Palette.color("accent"), 2))
            painter.drawRect(rect.adjusted(1, 1, -1, -1))

        # Text
        text_rect = self._text_rect(rect)
        placeholder = index.data(PLACEHOLDER_ROLE)
        text = index.data(Qt.DisplayRole) or ""
        painter.setFont(option.font)
        if not text and placeholder:
            painter.setPen(Palette.color("text_muted"))
            text = placeholder
        else:
            painter.setPen(Palette.color("text_primary"))

        alignment = index.data(Qt.TextAlignmentRole) or int(Qt.AlignLeft | Qt.AlignVCenter)
        elided = option.fontMetrics.elidedText(text, Qt.ElideRight, text_rect.width())
        painter.drawText(text_rect, Qt.AlignmentFlag(alignment), elided)

        # Chevron
        if self.show_chevron:
            chevron = self._chevron_pixmap(Palette.hex("icon_muted"))
            x = rect.right() - CELL_PADDING - CHEVRON_SIZE
            y = rect.center().y() - CHEVRON_SIZE // 2 + 1
            painter.drawPixmap(x, y, chevron)

        painter.restore()

    def sizeHint(self, option: QStyleOptionViewItem, index: QModelIndex):
        size = super().sizeHint(option, index)
        size.setHeight(int(option.fontMetrics.height() * 2.2))
        return size

    # editing
    def createEditor(self, parent, option: QStyleOptionViewItem, index: QModelIndex):
        editor = QLineEdit(parent)
        editor.setObjectName("importerCellEditor")
        editor.setFrame(False)
        alignment = index.data(Qt.TextAlignmentRole)
        if alignment:
            editor.setAlignment(Qt.AlignmentFlag(alignment))
        return editor

    def setEditorData(self, editor, index: QModelIndex):
        editor.setText(index.data(Qt.EditRole) or "")

    def setModelData(self, editor, model, index: QModelIndex):
        model.setData(index, editor.text(), Qt.EditRole)

    def updateEditorGeometry(self, editor, option: QStyleOptionViewItem, index: QModelIndex):
        editor.setGeometry(option.rect)

    # popup
    def is_chevron_hit(self, rect: QRect, pos: QPoint) -> bool:
        """
        Check if click position is on painted drop-down chevron.

        Args:
            rect (QRect): cell rectangle.
            pos (QPoint): click position (viewport coordinates).

        Returns:
            bool: True when chevron (right part of cell) was clicked.
        """
        if not self.show_chevron or not rect.contains(pos):
            return False
        return pos.x() >= rect.right() - (CELL_PADDING * 2 + CHEVRON_SIZE)

    def open_popup(self, editor):
        """
        Open editor's drop-down list / calendar. Cells without popup do nothing.

        Args:
            editor (QWidget): editor.
        """

    # helpers
    def _text_rect(self, rect: QRect) -> QRect:
        """
        Inner rectangle used for drawing text.

        Args:
            rect (QRect): cell rectangle.

        Returns:
            QRect: text rectangle.
        """
        if self.show_chevron:
            return rect.adjusted(CELL_PADDING, 0, -(CELL_PADDING * 2 + CHEVRON_SIZE), 0)
        return rect.adjusted(CELL_PADDING, 0, -CELL_PADDING, 0)

    def _commit_and_close(self, editor):
        """
        Commit editor value and close editor.

        Args:
            editor (QWidget): editor.
        """
        # Enter already committed and closed editor (view hides it) - e.g. combo
        # "activated" fires after delegate handled Return. Don't commit twice.
        if editor is None or not isValid(editor) or not editor.isVisible():
            return
        self.commitData.emit(editor)
        self.closeEditor.emit(editor, QStyledItemDelegate.NoHint)

    def _chevron_pixmap(self, color: str) -> QPixmap:
        """
        Chevron icon rendered in given colour (cached).

        Args:
            color (str): hex colour.

        Returns:
            QPixmap: chevron.
        """
        if color not in self._chevron_cache:
            svg = DOWN_ARROW_ICON.read_text()
            svg = svg.replace("{{ICON_COLOR}}", color).replace("currentColor", color)
            renderer = QSvgRenderer(svg.encode())
            pixmap = QPixmap(CHEVRON_SIZE, CHEVRON_SIZE)
            pixmap.fill(Qt.transparent)
            painter = QPainter(pixmap)
            renderer.render(painter, QRectF(0, 0, CHEVRON_SIZE, CHEVRON_SIZE))
            painter.end()
            self._chevron_cache[color] = pixmap
        return self._chevron_cache[color]


class ComboDelegate(ImporterCellDelegate):
    """Cell which can be typed or chosen from a list (operation type, categories)."""

    def __init__(self, options_provider: Callable[[int], list[str]], parent=None):
        """
        Args:
            options_provider (Callable[[int], list[str]]): returns options for given row.
            parent (QObject, optional): parent. Defaults to None.
        """
        super().__init__(parent, show_chevron=True)

        self.options_provider = options_provider

    # editing
    def createEditor(self, parent, option: QStyleOptionViewItem, index: QModelIndex):
        editor = ComboEditor(parent)
        editor.setObjectName("importerComboEditor")
        editor.setEditable(True)
        editor.setInsertPolicy(QComboBox.NoInsert)
        editor.addItems(self.options_provider(index.row()))
        editor.completer().setCompletionMode(QCompleter.PopupCompletion)
        editor.completer().setCaseSensitivity(Qt.CaseInsensitive)
        editor.completer().setFilterMode(Qt.MatchContains)
        # Picking value from list commits immediately
        editor.activated.connect(lambda _=None, e=editor: self._on_activated(e))
        return editor

    def setEditorData(self, editor, index: QModelIndex):
        editor.setEditText(index.data(Qt.EditRole) or "")

    def open_popup(self, editor):
        if isValid(editor) and editor.isVisible() and not editor.view().isVisible():
            editor.showPopup()

    def _on_activated(self, editor: QComboBox):
        """
        Commit value picked from list and close editor.

        Only picks from the opened list count - real pick (click / Enter in list) hides
        list before "activated". Activation while list is still open (emitted when it is
        being opened) is ignored, otherwise list would disappear instantly. Typed value
        + Enter also emits "activated", but view commits that itself.

        Args:
            editor (ComboEditor): editor.
        """
        if not isValid(editor) or not editor.list_opened or editor.view().isVisible():
            return
        QTimer.singleShot(0, lambda: self._commit_and_close(editor))

    def setModelData(self, editor, model, index: QModelIndex):
        model.setData(index, editor.currentText(), Qt.EditRole)

    def eventFilter(self, editor, event):
        # Let QComboBox popup keep focus without committing the editor
        if event.type() == QEvent.FocusOut and isinstance(editor, QComboBox):
            if editor.view().isVisible():
                return False
        return super().eventFilter(editor, event)


class DateDelegate(ImporterCellDelegate):
    """Date cell set with calendar popup - same input as date in transaction view (DateInput)."""

    DISPLAY_FORMAT = "dd.MM.yyyy"
    STORE_FORMAT = "yyyy-MM-dd"

    def __init__(self, parent=None):
        super().__init__(parent, show_chevron=True)

    # editing
    def createEditor(self, parent, option: QStyleOptionViewItem, index: QModelIndex):
        editor = QDateEdit(parent)
        editor.setObjectName("importerDateEditor")
        editor.setFrame(False)
        editor.setCalendarPopup(True)
        editor.setDisplayFormat(self.DISPLAY_FORMAT)
        # Picking day in calendar commits immediately
        editor.calendarWidget().clicked.connect(
            lambda _=None, e=editor: self._commit_and_close(e)
        )
        return editor

    def setEditorData(self, editor, index: QModelIndex):
        editor.setDate(self.to_qdate(index.data(Qt.EditRole) or ""))

    def open_popup(self, editor):
        # QDateEdit has no showPopup() - it opens calendar on press of its arrow
        if not isValid(editor) or not editor.isVisible():
            return
        calendar = editor.calendarWidget()
        if calendar is not None and calendar.isVisible():
            return
        press_arrow(editor)

    def setModelData(self, editor, model, index: QModelIndex):
        model.setData(index, editor.date().toString(self.STORE_FORMAT), Qt.EditRole)

    def eventFilter(self, editor, event):
        # Calendar popup takes focus - don't close editor while it's open
        if event.type() == QEvent.FocusOut and isinstance(editor, QDateEdit):
            calendar = editor.calendarWidget()
            if calendar is not None and calendar.isVisible():
                return False
        return super().eventFilter(editor, event)

    # helpers
    @classmethod
    def to_qdate(cls, text: str) -> QDate:
        """
        Convert cell text (YYYY-MM-DD or DD.MM.YYYY) to QDate. Today for empty/invalid text.

        Args:
            text (str): cell text.

        Returns:
            QDate: date for editor.
        """
        parsed = ImporterService.parse_date(text.strip())
        if parsed is None:
            return QDate.currentDate()
        return QDate.fromString(parsed, cls.STORE_FORMAT)
