import math
from PySide6.QtGui import QFont
from PySide6.QtCore import QAbstractTableModel, QModelIndex, Qt, Signal, QT_TRANSLATE_NOOP, QCoreApplication
from PySide6.QtGui import QColor
from ..service import UpcomingService
from app.core.app_state import AppState
from ..models import RecurringTransactionDisplay
from PySide6.QtCore import Qt
from app.core.theme.palette import Palette

from app.core.enums import OperationType
from app.core.utils import cast_date_to_proper_format
from app.core.localization import recurrence_label


class UpcomingTableModel(QAbstractTableModel):
    checkbox_clicked = Signal()

    COLUMNS = [
        "",
        QT_TRANSLATE_NOOP("UpcomingTableModel", "Name"),
        QT_TRANSLATE_NOOP("UpcomingTableModel", "Interval"),
        QT_TRANSLATE_NOOP("UpcomingTableModel", "Next due"),
        QT_TRANSLATE_NOOP("UpcomingTableModel", "Category"),
        QT_TRANSLATE_NOOP("UpcomingTableModel", "Amount"),
        QT_TRANSLATE_NOOP("UpcomingTableModel", "Active"),
    ]
    CHECKBOX_COL = 0
    CATEGORY_COL = 4
    ACTIVE_COL = 6

    def __init__(self, service: UpcomingService, app_state: AppState, parent=None):
        super().__init__(parent)
        self._service = service
        self._app_state = app_state
        self._rows: list[RecurringTransactionDisplay] = []
        self._total_count = 0
        self._page = 1
        self._page_size = 100
        self._sort_by = "next_due_date"
        self._sort_order = "ASC"
        self._search = ""
        self._is_selection_mode = False
        self._selected_ids: set[int] = set()

        self._app_state.page_size_changed.connect(self.set_page_size)

    # QAbstractModel method
    def rowCount(self, parent=QModelIndex()) -> int:
        """How many rows? View calls this constantly."""
        return len(self._rows)

    def columnCount(self, parent=QModelIndex()) -> int:
        """How many columns?"""
        return len(self.COLUMNS)

    def data(self, index: QModelIndex, role: int = Qt.DisplayRole):
        """What goes in cell at (index.row(), index.column())?"""
        if not index.isValid():
            return None

        row = self._rows[index.row()]
        col = index.column()

        # Checkbox column — handle CheckStateRole
        if col == self.CHECKBOX_COL:
            if role == Qt.CheckStateRole and self._is_selection_mode:
                return (
                    Qt.Checked
                    if row.recurring.id in self._selected_ids
                    else Qt.Unchecked
                )
            return None  # No display text in checkbox column

        # Category col setting
        if col == self.CATEGORY_COL:
            if role == Qt.UserRole:
                return (
                    row.recurring.is_active,
                    row.sub_category_color,
                    f"{row.main_category_name} / {row.sub_category_name}",
                )
            if role == Qt.DisplayRole:
                return ""
            return None
        
        # Active col setting
        if col == self.ACTIVE_COL:
            if role == Qt.UserRole:
                return (row.recurring.is_active, row.recurring.id)
            if role == Qt.DisplayRole:
                return ""
            return None

        # Remaining display roles
        if role == Qt.DisplayRole:
            # The text shown in the cell
            if col == 1:
                return row.recurring.title
            if col == 5:
                amount = row.recurring.amount
                op_type = row.recurring.operation_type
                sign = "+" if op_type == OperationType.INCOME else "−"
                return f"{sign}{amount:,.2f}".replace(",", " ").replace(".", ",")
            if col == 2:
                return recurrence_label(row.recurring.recurrence_interval)
            if col == 3:
                if not row.recurring.is_active: 
                    return "—"
                if row.is_overdue:
                    return QCoreApplication.translate("UpcomingTableModel", "{0} · overdue").format(
                        cast_date_to_proper_format(row.recurring.next_due_date)
                    )
                
                return cast_date_to_proper_format(row.recurring.next_due_date)

        if role == Qt.TextAlignmentRole:
            # text columns left, money right, toggle centred
            if col == 5:
                return int(Qt.AlignVCenter | Qt.AlignRight)
            if col == self.ACTIVE_COL:
                return int(Qt.AlignCenter)
            return int(Qt.AlignVCenter | Qt.AlignLeft)

        if role == Qt.FontRole:
            if col == 5 or (col == 3 and row.is_overdue and row.recurring.is_active):
                font = QFont()
                font.setWeight(QFont.Weight.DemiBold)
                return font

        if role == Qt.ForegroundRole:
            if not row.recurring.is_active and col in [1,2,3,4,5]:
                return Palette.color("text_muted") 
            if col == 3 and row.is_overdue:
                return Palette.color("danger") 
            if col in (2, 3):  # secondary columns: interval, next due
                return Palette.color("text_secondary")
            if col == 5:
                return Palette.operation(
                    row.recurring.operation_type
                )

        return None  # Always return None for unhandled roles

    def headerData(self, section: int, orientation, role: int = Qt.DisplayRole):
        """What's the header text for this column?"""
        if orientation == Qt.Horizontal and role == Qt.TextAlignmentRole:
            if section == 5:
                return int(Qt.AlignVCenter | Qt.AlignRight)
            if section == self.ACTIVE_COL:
                return int(Qt.AlignCenter)
            return int(Qt.AlignVCenter | Qt.AlignLeft)
        if role != Qt.DisplayRole:
            return None
        if orientation == Qt.Horizontal:
            text = self.COLUMNS[section]
            return QCoreApplication.translate("UpcomingTableModel", text) if text else text
        return None

    def retranslate(self) -> None:
        """Tell the view that headers and translated cells changed after a language switch."""
        self.headerDataChanged.emit(Qt.Horizontal, 0, len(self.COLUMNS) - 1)
        if self.rowCount() and self.columnCount():
            self.dataChanged.emit(
                self.index(0, 0), self.index(self.rowCount() - 1, self.columnCount() - 1)
            )

    def setData(self, index, value, role=Qt.EditRole):
        """Called when user clicks a checkbox."""
        if not index.isValid():
            return False

        if index.column() == self.CHECKBOX_COL and role == Qt.CheckStateRole:
            tx_id = self._rows[index.row()].recurring.id
            if value == Qt.Checked:
                self._selected_ids.add(tx_id)
            else:
                self._selected_ids.discard(tx_id)
            self.dataChanged.emit(index, index, [Qt.CheckStateRole])
            self.checkbox_clicked.emit()
            return True
        return False

    def flags(self, index):
        """Tells Qt which cells are checkable, editable, selectable."""
        base_flags = Qt.ItemIsEnabled | Qt.ItemIsSelectable

        if index.column() == self.CHECKBOX_COL and self._is_selection_mode:
            return base_flags | Qt.ItemIsUserCheckable

        return base_flags

    # Set & reload methods
    def reload(self):
        """Reload table model data"""
        wallet_id = self._app_state.active_wallet_id

        if wallet_id is None:
            self.beginResetModel()
            self._rows = []
            self._total_count = 0
            self.endResetModel()

            return

        self.beginResetModel()
        self._rows = self._service.get_paginated_for_display(
            wallet_id=wallet_id,
            page=self._page,
            page_size=self._page_size,
            sort_by=self._sort_by,
            sort_order=self._sort_order,
            search=self._search,
        )
        self._total_count = self._service.get_count(
            wallet_id=wallet_id, search=self._search
        )
        self.endResetModel()

    def set_page(self, page: int):
        """Set current page"""
        self._page = page
        self._selected_ids = set()

        self.reload()

    def set_sort(self, column, order):
        """Set sorting"""
        self._sort_by = column
        self._sort_order = order
        self._page = 1
        self.reload()

    def set_search(self, query):
        """Set search query"""
        self._search = query
        self._page = 1

        self.reload()

    def set_selection_mode(self, enabled: bool):
        """Set selection mode"""
        self._is_selection_mode = enabled
        if not enabled:
            self._selected_ids.clear()
        self.beginResetModel()
        self.endResetModel()

    def select_all(self):
        """Select all displayed rows"""
        self._selected_ids = {row.recurring.id for row in self._rows}
        self._notify_checkbox_column_changed()

    def deselect_all(self):
        """Deselect all rows"""
        self._selected_ids = set()
        self._notify_checkbox_column_changed()

    def toggle_select_all(self):
        """Toggle select all"""
        if not self.all_selected():
            self.select_all()
        else:
            self.deselect_all()

    def _notify_checkbox_column_changed(self):
        """Tell view to re-query checkbox state for all rows."""
        if not self._rows:
            return
        top = self.index(0, self.CHECKBOX_COL)
        bottom = self.index(self.rowCount() - 1, self.CHECKBOX_COL)
        self.dataChanged.emit(top, bottom, [Qt.CheckStateRole])
        self.checkbox_clicked.emit()

    def all_selected(self):
        """Check if all rows are selected"""
        return len(self._selected_ids) == self.rowCount()

    def get_selected_ids(self) -> list[int]:
        """Get selected ids"""
        return list(self._selected_ids)

    def get_row_recurring(self, row: int):
        """Get tranasaction for row id"""
        if 0 <= row < len(self._rows):
            return self._rows[row].recurring
        return None

    def total_pages(self) -> int:
        """Get total pages count"""
        if self._total_count == 0:
            return 1
        return math.ceil(self._total_count / self._page_size)

    def set_page_size(self, size: int):
        self._page_size = size
        self._page = 1 
        self.reload()

    @property
    def page_size(self) -> int:
        return self._page_size
    
    @property
    def current_page(self) -> int:
        return self._page

    @property
    def total_count(self) -> int:
        return self._total_count

    @property
    def is_selection_mode(self) -> bool:
        return self._is_selection_mode

    @property
    def sort_by(self) -> str:
        return self._sort_by

    @property
    def sort_order(self) -> str:
        return self._sort_order
