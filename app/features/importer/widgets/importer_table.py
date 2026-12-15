from typing import Callable

from PySide6.QtCore import Qt, QAbstractTableModel, QModelIndex, QT_TRANSLATE_NOOP, QCoreApplication
from PySide6.QtGui import QFont

from app.core.theme.palette import Palette
from ..models import ImportRow, RowIssue

TITLE_COL = 0
DATE_COL = 2
OPERATION_COL = 3
MAIN_COL = 4
SUB_COL = 5
AMOUNT_COL = 7

INVALID_ROLE = Qt.UserRole + 1
PLACEHOLDER_ROLE = Qt.UserRole + 2


class ImporterTableModel(QAbstractTableModel):
    """Editable model of importer rows. Last row is a placeholder - typing into it adds a row."""

    # Column names shown in the table header
    COLUMNS = [
        QT_TRANSLATE_NOOP("ImporterTableModel", "Title"),
        QT_TRANSLATE_NOOP("ImporterTableModel", "Description (optional)"),
        QT_TRANSLATE_NOOP("ImporterTableModel", "Date"),
        QT_TRANSLATE_NOOP("ImporterTableModel", "Operation type"),
        QT_TRANSLATE_NOOP("ImporterTableModel", "Main category"),
        QT_TRANSLATE_NOOP("ImporterTableModel", "Sub category"),
        QT_TRANSLATE_NOOP("ImporterTableModel", "Merchant (optional)"),
        QT_TRANSLATE_NOOP("ImporterTableModel", "Amount"),
    ]
    # Same columns without "(optional)", used as field names in messages
    FIELD_NAMES = [
        QT_TRANSLATE_NOOP("ImporterTableModel", "Title"),
        QT_TRANSLATE_NOOP("ImporterTableModel", "Description"),
        QT_TRANSLATE_NOOP("ImporterTableModel", "Date"),
        QT_TRANSLATE_NOOP("ImporterTableModel", "Operation type"),
        QT_TRANSLATE_NOOP("ImporterTableModel", "Main category"),
        QT_TRANSLATE_NOOP("ImporterTableModel", "Sub category"),
        QT_TRANSLATE_NOOP("ImporterTableModel", "Merchant"),
        QT_TRANSLATE_NOOP("ImporterTableModel", "Amount"),
    ]
    PLACEHOLDER_TEXT = QT_TRANSLATE_NOOP("ImporterTableModel", "Type here to add a row…")

    def __init__(self, parent=None):
        super().__init__(parent)

        self._rows: list[ImportRow] = []
        self._issues: dict[tuple[int, int], str] = {}
        self._bad_rows: set[int] = set()
        self._currency = ""
        self._row_factory: Callable[[int, str], ImportRow] | None = None

    # Qt model API
    def rowCount(self, parent=QModelIndex()) -> int:
        if parent.isValid():
            return 0
        return len(self._rows) + 1

    def columnCount(self, parent=QModelIndex()) -> int:
        if parent.isValid():
            return 0
        return len(self.COLUMNS)

    def data(self, index: QModelIndex, role=Qt.DisplayRole):
        if not index.isValid():
            return None

        row, column = index.row(), index.column()
        is_placeholder = self.is_placeholder(row)

        match role:
            case Qt.DisplayRole | Qt.EditRole:
                if is_placeholder:
                    return ""
                return self._rows[row].get(column)
            case Qt.ToolTipRole:
                return self._issues.get((row, column))
            case Qt.TextAlignmentRole:
                if column == AMOUNT_COL:
                    return int(Qt.AlignRight | Qt.AlignVCenter)
                return int(Qt.AlignLeft | Qt.AlignVCenter)
            case _ if role == INVALID_ROLE:
                return (row, column) in self._issues
            case _ if role == PLACEHOLDER_ROLE:
                if is_placeholder and column == TITLE_COL:
                    return QCoreApplication.translate("ImporterTableModel", self.PLACEHOLDER_TEXT)
                return None

        return None

    def setData(self, index: QModelIndex, value, role=Qt.EditRole) -> bool:
        if not index.isValid() or role != Qt.EditRole:
            return False

        text = "" if value is None else str(value).strip()
        row, column = index.row(), index.column()

        if self.is_placeholder(row):
            if not text:
                return False
            if self._row_factory is not None:
                new_row = self._row_factory(column, text)
            else:
                new_row = ImportRow()
                new_row.set(column, text)
            self.insert_rows(len(self._rows), [new_row])
            return True

        if self._rows[row].get(column) == text:
            return False

        self._rows[row].set(column, text)
        self.dataChanged.emit(index, index, [Qt.DisplayRole, Qt.EditRole])
        return True

    def relabel_column(self, column: int, relabel: Callable[[str], str]) -> None:
        """Rewrite every value of a column, e.g. operation types after a language switch.

        Emits dataChanged without Qt.EditRole: values change their wording only,
        not their meaning.

        Args:
            column (int): column index.
            relabel (Callable[[str], str]): returns the new text for a value.
        """
        changed = False
        for row in self._rows:
            text = relabel(row.get(column))
            if text != row.get(column):
                row.set(column, text)
                changed = True
        if changed and self._rows:
            self.dataChanged.emit(
                self.index(0, column), self.index(len(self._rows) - 1, column), [Qt.DisplayRole]
            )

    def flags(self, index: QModelIndex):
        if not index.isValid():
            return Qt.NoItemFlags
        return Qt.ItemIsEnabled | Qt.ItemIsSelectable | Qt.ItemIsEditable

    def field_names(self) -> list[str]:
        """Return the column names for messages, in the active language.

        Returns:
            list[str]: Translated field names without "(optional)".
        """
        return [QCoreApplication.translate("ImporterTableModel", name) for name in self.FIELD_NAMES]

    def retranslate(self) -> None:
        """Tell views that headers and the placeholder row changed language."""
        self.headerDataChanged.emit(Qt.Horizontal, 0, len(self.COLUMNS) - 1)
        if self.rowCount():
            self.dataChanged.emit(
                self.index(0, 0), self.index(self.rowCount() - 1, len(self.COLUMNS) - 1)
            )

    def headerData(self, section: int, orientation, role=Qt.DisplayRole):
        if orientation == Qt.Horizontal:
            match role:
                case Qt.DisplayRole:
                    if section == AMOUNT_COL and self._currency:
                        return QCoreApplication.translate("ImporterTableModel", "Amount ({0})").format(self._currency)
                    return QCoreApplication.translate("ImporterTableModel", self.COLUMNS[section])
                case Qt.TextAlignmentRole:
                    if section == AMOUNT_COL:
                        return int(Qt.AlignRight | Qt.AlignVCenter)
                    return int(Qt.AlignLeft | Qt.AlignVCenter)
            return None

        match role:
            case Qt.DisplayRole:
                return "*" if self.is_placeholder(section) else str(section + 1)
            case Qt.TextAlignmentRole:
                return int(Qt.AlignCenter)
            case Qt.ForegroundRole:
                if section in self._bad_rows:
                    return Palette.color("invalid_text")
                if self.is_placeholder(section):
                    return Palette.color("accent")
            case Qt.BackgroundRole:
                if section in self._bad_rows:
                    return Palette.color("invalid_cell_bg")
            case Qt.FontRole:
                if section in self._bad_rows or self.is_placeholder(section):
                    font = QFont()
                    font.setBold(True)
                    return font
        return None

    # ui manipulations
    def set_rows(self, rows: list[ImportRow]):
        """
        Replace all rows.

        Args:
            rows (list[ImportRow]): new rows.
        """
        self.beginResetModel()
        self._rows = list(rows)
        self._issues.clear()
        self._bad_rows.clear()
        self.endResetModel()

    def insert_rows(self, position: int, rows: list[ImportRow]):
        """
        Insert rows at position.

        Args:
            position (int): row index.
            rows (list[ImportRow]): rows to insert.
        """
        if not rows:
            return
        position = max(0, min(position, len(self._rows)))
        self.beginInsertRows(QModelIndex(), position, position + len(rows) - 1)
        self._rows[position:position] = rows
        self.endInsertRows()

    def remove_rows(self, row_indexes: list[int]):
        """
        Remove rows with given indexes (placeholder is ignored).

        Args:
            row_indexes (list[int]): row indexes.
        """
        valid = sorted({r for r in row_indexes if 0 <= r < len(self._rows)}, reverse=True)
        for row in valid:
            self.beginRemoveRows(QModelIndex(), row, row)
            del self._rows[row]
            self.endRemoveRows()

    def clear(self):
        """Remove every row"""
        self.set_rows([])

    def set_issues(self, issues: list[RowIssue]):
        """
        Mark invalid cells and rows.

        Args:
            issues (list[RowIssue]): validation problems.
        """
        self._issues = {(i.row, i.column): i.message for i in issues}
        self._bad_rows = {i.row for i in issues}

        if self.rowCount() > 0:
            self.dataChanged.emit(
                self.index(0, 0),
                self.index(self.rowCount() - 1, self.columnCount() - 1),
                [Qt.ToolTipRole, INVALID_ROLE],
            )
            self.headerDataChanged.emit(Qt.Vertical, 0, self.rowCount() - 1)

    def set_row_factory(self, factory: Callable[[int, str], ImportRow] | None):
        """
        Set function building row typed into placeholder (used for default values).

        Args:
            factory (Callable[[int, str], ImportRow] | None): gets typed column and value,
                returns new row containing that value.
        """
        self._row_factory = factory

    def set_currency(self, currency: str):
        """set currency code shown in amount header"""
        self._currency = currency or ""
        self.headerDataChanged.emit(Qt.Horizontal, AMOUNT_COL, AMOUNT_COL)

    # helpers
    def rows(self) -> list[ImportRow]:
        """all rows (without placeholder)"""
        return self._rows

    def row_count_filled(self) -> int:
        """number of non blank rows"""
        return sum(1 for row in self._rows if not row.is_blank())

    def bad_row_count(self) -> int:
        """number of rows with at least one issue"""
        return len(self._bad_rows)

    def is_placeholder(self, row: int) -> bool:
        """True for trailing "new row" placeholder"""
        return row == len(self._rows)

    def row_value(self, row: int, column: int) -> str:
        """value of cell or empty string for placeholder"""
        if 0 <= row < len(self._rows):
            return self._rows[row].get(column)
        return ""
