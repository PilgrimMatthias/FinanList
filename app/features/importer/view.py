from datetime import datetime
from pathlib import Path

from PySide6.QtCore import (
    Qt,
    QEvent,
    QModelIndex,
    QItemSelection,
    QItemSelectionModel,
    QPoint,
    QTimer,
    QT_TRANSLATE_NOOP,
)
from PySide6.QtGui import QAction, QKeySequence, QGuiApplication, QCloseEvent
from PySide6.QtWidgets import (
    QMainWindow,
    QWidget,
    QFrame,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QTableView,
    QAbstractItemView,
    QHeaderView,
    QStatusBar,
    QFileDialog,
    QMessageBox,
    QApplication,
    QMenu,
)

from app.config import IMPORTER_WINDOW_WIDTH, IMPORTER_WINDOW_HEIGHT, APP_NAME
from app.core import PushButton, show_error, show_confirmation
from app.core.utils import center_window
from app.core.app_state import AppState
from app.core.localization import (
    Retranslatable,
    match_source,
    operation_type_label,
    operation_type_labels,
    parse_operation_type,
)
from app.core.enums import OperationType
from app.core.exceptions import ValidationError
from app.core.constants import (
    IMPORT_CONTEXT,
    FILE_NAMES_CONTEXT,
    IMPORT_TEMPLATE_COLUMNS,
    file_text,
    DEF_IMPORT_TEMPLATE_FILE_NAME,
    DEF_IMPORT_EXPORT_FILE_NAME,
    DEF_CATEGORIES_FILE_NAME,
)

from .service import ImporterService
from .models import ImportRow
from .widgets.importer_table import (
    ImporterTableModel,
    DATE_COL,
    OPERATION_COL,
    MAIN_COL,
    SUB_COL,
)
from .widgets.cell_delegates import ImporterCellDelegate, ComboDelegate, DateDelegate
from .widgets.row_header import RowHeaderView
from .widgets.issues_dialog import ImportIssuesDialog

BASE_FONT_PX = 13
ZOOM_STEP = 10
ZOOM_MIN = 70
ZOOM_MAX = 160

# Column widths in em (font size) - same proportions as mockup
COLUMN_WIDTHS_EM = [14, 15, 9, 10.5, 11, 11.5, 11.5, 8.5]
ROW_HEADER_WIDTH_EM = 3.6
ROW_HEIGHT_EM = 2.6


class ImporterView(Retranslatable, QMainWindow):
    """Standalone window for bulk adding transactions typed, pasted or loaded from template."""

    def __init__(self, service: ImporterService, app_state: AppState, parent=None):
        super().__init__(parent=parent)

        self.service = service
        self.app_state = app_state

        self.model = ImporterTableModel(self)
        self.model.set_row_factory(self._new_row)
        self._tree: dict[str, dict[str, int]] = {}
        self._wallet_name = ""
        self._zoom = 100
        self._issues = []
        self._translatable: list[tuple[object, str]] = []  # (QMenu/QAction, source text)

        self._init_view()
        self._init_menu()
        self.retranslate_ui()
        self._reload()

        self.model.dataChanged.connect(self._on_data_changed)
        self.model.rowsInserted.connect(self._revalidate)
        self.model.rowsRemoved.connect(self._revalidate)
        self.model.modelReset.connect(self._revalidate)
        self.table.selectionModel().selectionChanged.connect(self._update_delete_btn)

        self.app_state.category_changed.connect(lambda _=None: self._reload())
        self.app_state.wallet_changed.connect(lambda _=None: self._reload())

    def _init_view(self):
        self.setObjectName("importerWindow")
        self.setWindowFlag(Qt.Window, True)

        central = QWidget(self)
        central.setObjectName("importerCentral")

        # Info row
        info_frame = QFrame(central)
        info_frame.setObjectName("importerInfoRow")
        info_layout = QHBoxLayout(info_frame)
        info_layout.setContentsMargins(16, 14, 16, 14)
        info_layout.setSpacing(18)

        self.import_btn = PushButton(
            width=110,
            height=40,
            object_name="primaryButton",
            on_click=self._on_import,
        )

        self.delete_btn = PushButton(
            width=110,
            height=40,
            object_name="dangerButton",
            on_click=self._on_delete_rows,
        )
        self.delete_btn.setEnabled(False)

        actions_layout = QHBoxLayout()
        actions_layout.setSpacing(8)
        actions_layout.addWidget(self.import_btn)
        actions_layout.addWidget(self.delete_btn)

        self.info_label = QLabel(info_frame)
        self.info_label.setObjectName("importerInfoText")
        self.info_label.setWordWrap(True)
        self.info_label.setTextFormat(Qt.RichText)

        self.rows_chip = QLabel(info_frame)
        self.rows_chip.setObjectName("importerChip")
        self.state_chip = QLabel(info_frame)
        self.state_chip.setObjectName("importerChip")

        chips_layout = QHBoxLayout()
        chips_layout.setSpacing(8)
        chips_layout.addWidget(self.state_chip, 0, Qt.AlignVCenter)
        chips_layout.addWidget(self.rows_chip, 0, Qt.AlignVCenter)

        info_layout.addLayout(actions_layout)
        info_layout.addWidget(self.info_label, 1)
        info_layout.addLayout(chips_layout)

        # Table
        self.table = QTableView(central)
        self.table.setObjectName("importerTable")
        self.table.setModel(self.model)
        self.table.setVerticalHeader(RowHeaderView(self.table))
        self.table.setShowGrid(False)
        self.table.setMouseTracking(True)
        self.table.setWordWrap(False)
        self.table.setSelectionBehavior(QAbstractItemView.SelectItems)
        self.table.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.table.setEditTriggers(
            QAbstractItemView.DoubleClicked
            | QAbstractItemView.EditKeyPressed
            | QAbstractItemView.AnyKeyPressed
        )
        self.table.setHorizontalScrollMode(QAbstractItemView.ScrollPerPixel)
        self.table.setVerticalScrollMode(QAbstractItemView.ScrollPerPixel)

        horizontal_header = self.table.horizontalHeader()
        horizontal_header.setSectionResizeMode(QHeaderView.Interactive)
        horizontal_header.setStretchLastSection(True)
        horizontal_header.setHighlightSections(False)
        horizontal_header.setSectionsClickable(False)

        vertical_header = self.table.verticalHeader()
        vertical_header.setSectionResizeMode(QHeaderView.Fixed)
        vertical_header.sectionClicked.connect(self._update_delete_btn)

        # Delegates
        self.cell_delegate = ImporterCellDelegate(self.table)
        self.operation_delegate = ComboDelegate(self._operation_options, self.table)
        self.main_delegate = ComboDelegate(self._main_options, self.table)
        self.sub_delegate = ComboDelegate(self._sub_options, self.table)
        self.date_delegate = DateDelegate(self.table)
        self.table.setItemDelegate(self.cell_delegate)
        self.table.setItemDelegateForColumn(DATE_COL, self.date_delegate)
        self.table.setItemDelegateForColumn(OPERATION_COL, self.operation_delegate)
        self.table.setItemDelegateForColumn(MAIN_COL, self.main_delegate)
        self.table.setItemDelegateForColumn(SUB_COL, self.sub_delegate)

        # Single click enters edit mode (and opens list / calendar when chevron clicked)
        self._press_pos: QPoint | None = None
        self.table.installEventFilter(self)
        self.table.viewport().installEventFilter(self)
        self.table.clicked.connect(self._on_cell_clicked)

        # Status bar
        status_bar = QStatusBar(self)
        status_bar.setObjectName("importerStatusBar")
        status_bar.setSizeGripEnabled(False)
        self._status_texts = []
        for text in (
            QT_TRANSLATE_NOOP("ImporterView", "Decimal separator: comma (45,90)"),
            QT_TRANSLATE_NOOP("ImporterView", "Dates: pick from calendar or type YYYY-MM-DD / DD.MM.YYYY"),
            QT_TRANSLATE_NOOP("ImporterView", "Hover a red cell to see what's wrong"),
        ):
            label = QLabel(status_bar)
            label.setObjectName("importerStatusText")
            status_bar.addWidget(label)
            self._status_texts.append((label, text))
        self.zoom_label = QLabel(status_bar)
        self.zoom_label.setObjectName("importerStatusText")
        status_bar.addPermanentWidget(self.zoom_label)
        self.setStatusBar(status_bar)

        # Main layout
        main_layout = QVBoxLayout(central)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        main_layout.addWidget(info_frame)
        main_layout.addWidget(self.table, 1)
        self.setCentralWidget(central)

        self._apply_zoom()
        self._update_chips()

        center_window(self, IMPORTER_WINDOW_WIDTH, IMPORTER_WINDOW_HEIGHT, fix_size=True)
        self.setWindowFlags(
            Qt.Window
            | Qt.WindowCloseButtonHint
            | Qt.WindowMaximizeButtonHint
            | Qt.WindowMinimizeButtonHint
        )

    def _init_menu(self):
        menu_bar = self.menuBar()
        menu_bar.setObjectName("importerMenuBar")
        menu_bar.setNativeMenuBar(False)

        # File
        file_menu = self._add_menu(menu_bar, QT_TRANSLATE_NOOP("ImporterView", "&File"))
        self._add_action(file_menu, QT_TRANSLATE_NOOP("ImporterView", "Import from template…"), self._on_load_file, QKeySequence.Open)
        self._add_action(file_menu, QT_TRANSLATE_NOOP("ImporterView", "Export to template file…"), self._on_export, "Ctrl+E")
        file_menu.addSeparator()
        self._add_action(file_menu, QT_TRANSLATE_NOOP("ImporterView", "Download template…"), self._on_save_template)
        self._add_action(file_menu, QT_TRANSLATE_NOOP("ImporterView", "Download my categories…"), self._on_save_categories)

        # Edit
        edit_menu = self._add_menu(menu_bar, QT_TRANSLATE_NOOP("ImporterView", "&Edit"))
        self._add_action(edit_menu, QT_TRANSLATE_NOOP("ImporterView", "Clear table"), self._on_clear, "Ctrl+Shift+Del")

        # View
        view_menu = self._add_menu(menu_bar, QT_TRANSLATE_NOOP("ImporterView", "&View"))
        self._add_action(
            view_menu, QT_TRANSLATE_NOOP("ImporterView", "Increase font size"), lambda: self._change_zoom(ZOOM_STEP),
            [QKeySequence(QKeySequence.ZoomIn), QKeySequence("Ctrl+=")],
        )
        self._add_action(
            view_menu, QT_TRANSLATE_NOOP("ImporterView", "Decrease font size"), lambda: self._change_zoom(-ZOOM_STEP),
            QKeySequence.ZoomOut,
        )
        view_menu.addSeparator()
        self._add_action(view_menu, QT_TRANSLATE_NOOP("ImporterView", "Reset to 100%"), self._reset_zoom, "Ctrl+0")

    def retranslate_ui(self) -> None:
        """Set every text of the window in the active language."""
        self.setWindowTitle(self.tr("Import transactions — {0}").format(APP_NAME))
        self.import_btn.setText(self.tr("Import"))
        self.import_btn.setToolTip(self.tr("Check every row and add them to the wallet"))
        self.delete_btn.setToolTip(self.tr("Delete the selected rows (Del)"))
        self._update_delete_btn()
        for label, source in self._status_texts:
            label.setText(self.tr(source))
        for item, source in self._translatable:
            if isinstance(item, QMenu):
                item.setTitle(self.tr(source))
            else:
                item.setText(self.tr(source))
        self._update_info_text()
        self._update_chips()
        self._update_zoom_label()
        self.model.retranslate()
        # Operation types follow the language; texts not recognised stay as typed
        self.model.relabel_column(OPERATION_COL, self._relabel_operation)
        self._revalidate()  # issue messages in the new language

    # events
    def showEvent(self, event):
        super().showEvent(event)
        self._reload()

    def closeEvent(self, event: QCloseEvent):
        """Closing checks the table and imports rows - same as Import button."""
        if self.model.row_count_filled() == 0:
            self.model.clear()
            event.accept()
            return

        self._revalidate()
        if self._issues:
            dialog = ImportIssuesDialog(
                self._issues, self.model.field_names(), from_close=True, parent=self
            )
            dialog.exec()
            if dialog.choice == ImportIssuesDialog.DISCARD:
                self.model.clear()
                event.accept()
            else:
                self._focus_first_issue()
                event.ignore()
            return

        if self._import_rows():
            event.accept()
        else:
            event.ignore()

    def eventFilter(self, watched, event):
        # Remember where plain left click happened (modifier clicks are for selecting)
        if watched is self.table.viewport() and event.type() == QEvent.MouseButtonPress:
            plain = event.button() == Qt.LeftButton and not (
                event.modifiers() & (Qt.ShiftModifier | Qt.ControlModifier | Qt.MetaModifier)
            )
            self._press_pos = event.position().toPoint() if plain else None

        if watched is self.table and event.type() == QEvent.KeyPress:
            if self.table.state() != QAbstractItemView.EditingState:
                if event.matches(QKeySequence.Copy):
                    self._copy_selection()
                    return True
                if event.matches(QKeySequence.Paste):
                    self._paste_clipboard()
                    return True
                if event.key() in (Qt.Key_Delete, Qt.Key_Backspace):
                    if self._selected_rows():
                        self._on_delete_rows()
                    else:
                        self._clear_selected_cells()
                    return True
        return super().eventFilter(watched, event)

    # ui manipulations
    def _reload(self):
        """
        Reload wallet info and categories, then check rows again.
        """
        wallet = self.service.get_active_wallet()
        self._wallet_name = wallet.name if wallet else ""
        self.model.set_currency(wallet.currency.name if wallet and wallet.currency else "")
        self._tree = self.service.get_category_tree()

        self._update_info_text()
        self._revalidate()

    def _update_info_text(self):
        """Set the intro text naming the target wallet."""
        self.info_label.setText(
            self.tr(
                "<b>Transaction importer</b> is a tool for adding many transactions at once — type, paste (Ctrl+V) or load rows from a template, then press Import to add them to <b>{0}</b>."
            ).format(self._escape(self._wallet_name))
        )

    def _revalidate(self, *args):
        """
        Validate every row and mark problems in table and chips.
        """
        self._issues = self.service.validate_rows(self.model.rows(), self._tree)
        self.model.set_issues(self._issues)
        self._update_chips()
        self._update_delete_btn()

    def _on_cell_clicked(self, index: QModelIndex):
        """
        Enter edit mode on single click. Click on chevron also opens list / calendar.

        Args:
            index (QModelIndex): clicked cell.
        """
        pos, self._press_pos = self._press_pos, None
        if pos is None or not index.isValid():
            return

        self.table.edit(index)

        delegate = self.table.itemDelegateForIndex(index)
        if delegate.is_chevron_hit(self.table.visualRect(index), pos):
            # Wait until editor is shown and focused
            QTimer.singleShot(0, lambda: self._open_editor_popup(index))

    def _open_editor_popup(self, index: QModelIndex):
        """
        Open drop-down list / calendar of editor in cell.

        Args:
            index (QModelIndex): edited cell.
        """
        if self.table.currentIndex() != index:
            return
        # Focus can be inside editor (e.g. combo line edit) - editor is viewport's child
        editor = QApplication.focusWidget()
        viewport = self.table.viewport()
        while editor is not None and editor.parentWidget() is not viewport:
            editor = editor.parentWidget()
        if editor is None:
            return
        self.table.itemDelegateForIndex(index).open_popup(editor)

    def _on_data_changed(self, top_left, bottom_right, roles=()):
        """Re-validate only when values were edited (not on issue marking)"""
        if not roles or Qt.EditRole in roles:
            self._revalidate()

    def _update_chips(self):
        """
        Update "N rows" and state chips.
        """
        filled = self.model.row_count_filled()
        bad = self.model.bad_row_count()

        self.rows_chip.setText(self.tr("%n row(s)", "", filled))

        if bad:
            self.state_chip.setText(self.tr("{0} to fix").format(bad))
            self._set_chip_state(self.state_chip, "bad")
            self.state_chip.show()
        elif filled:
            self.state_chip.setText(self.tr("Ready to import"))
            self._set_chip_state(self.state_chip, "ok")
            self.state_chip.show()
        else:
            self.state_chip.hide()

    def _update_delete_btn(self, *args):
        """
        Enable delete button when whole rows are selected.
        """
        count = len(self._selected_rows())
        self.delete_btn.setEnabled(count > 0)
        self.delete_btn.setText(
            self.tr("Delete ({0})").format(count) if count > 1 else self.tr("Delete")
        )

    def _on_import(self):
        """
        Check rows and import them. Shows problems when any row is invalid.
        """
        if self.table.state() == QAbstractItemView.EditingState:
            self.table.setFocus()

        if self.model.row_count_filled() == 0:
            self.statusBar().showMessage(self.tr("Nothing to import — add some rows first."), 4000)
            return

        self._revalidate()
        if self._issues:
            dialog = ImportIssuesDialog(self._issues, self.model.field_names(), parent=self)
            dialog.exec()
            self._focus_first_issue()
            return

        self._import_rows()

    def _import_rows(self) -> bool:
        """
        Write rows to database and clear the table.

        Returns:
            bool: True when import succeeded.
        """
        try:
            count = self.service.import_rows(self.model.rows())
        except ValidationError as e:
            show_error(self, str(e))
            return False
        except Exception as e:
            show_error(self, self.tr("Something went wrong, nothing was imported: {0}").format(e))
            return False

        self.model.clear()
        QMessageBox.information(
            self,
            self.tr("Import finished"),
            self.tr("%n transaction(s) added to wallet {0}.", "", count).format(self._wallet_name),
        )
        return True

    def _on_delete_rows(self):
        """
        Delete selected rows.
        """
        rows = self._selected_rows()
        if not rows:
            return
        self.model.remove_rows(rows)
        self.table.clearSelection()

    def _clear_selected_cells(self):
        """
        Empty values of selected cells.
        """
        for index in self.table.selectionModel().selectedIndexes():
            if not self.model.is_placeholder(index.row()):
                self.model.setData(index, "", Qt.EditRole)

    def _on_clear(self):
        """
        Clear whole table after confirmation.
        """
        if self.model.row_count_filled() == 0:
            self.model.clear()
            return
        if show_confirmation(
            self,
            self.tr(
                "Nothing has been saved to your wallet yet, so these rows will be lost. Export them first if you want to keep a copy."
            ),
            title=self.tr("Clear table?"),
            confirm_text=self.tr("Clear table"),
        ):
            self.model.clear()

    def _on_load_file(self):
        """
        Load rows from template file and append them to table.
        """
        path, _ = QFileDialog.getOpenFileName(
            self,
            self.tr("Import from template"),
            "",
            self.tr("Excel (*.xlsx);;Comma-separated values (*.csv)"),
        )
        if not path:
            return

        try:
            rows = self.service.read_file(path)
        except ValidationError as e:
            show_error(self, str(e))
            return

        self._append_rows(rows)
        self.statusBar().showMessage(
            self.tr("Loaded %n row(s) from {0}.", "", len(rows)).format(Path(path).name), 5000
        )

    def _on_export(self):
        """
        Export current rows to template file.
        """
        path = self._ask_save_path(
            QT_TRANSLATE_NOOP("ImporterView", "Export to template file"),
            file_text(DEF_IMPORT_EXPORT_FILE_NAME, FILE_NAMES_CONTEXT).format(
                date=datetime.now().strftime("%Y-%m-%d")
            ),
        )
        if path:
            self._save(lambda: self.service.export_rows(self.model.rows(), path), path)

    def _on_save_template(self):
        """
        Save blank template for user.
        """
        path = self._ask_save_path(
            QT_TRANSLATE_NOOP("ImporterView", "Download template"),
            file_text(DEF_IMPORT_TEMPLATE_FILE_NAME, FILE_NAMES_CONTEXT),
        )
        if path:
            self._save(lambda: self.service.save_template(path), path)

    def _on_save_categories(self):
        """
        Save categories of active wallet.
        """
        path = self._ask_save_path(
            QT_TRANSLATE_NOOP("ImporterView", "Download my categories"),
            file_text(DEF_CATEGORIES_FILE_NAME, FILE_NAMES_CONTEXT).format(
                date=datetime.now().strftime("%Y-%m-%d")
            ),
        )
        if path:
            self._save(lambda: self.service.save_categories(path), path)

    def _change_zoom(self, step: int):
        """
        Change table font size.

        Args:
            step (int): zoom change in percent.
        """
        self._zoom = max(ZOOM_MIN, min(ZOOM_MAX, self._zoom + step))
        self._apply_zoom()

    def _reset_zoom(self):
        """reset zoom to 100%"""
        self._zoom = 100
        self._apply_zoom()

    def _apply_zoom(self):
        """
        Apply font size, row heights and column widths for current zoom.
        """
        px = round(BASE_FONT_PX * self._zoom / 100)
        self.table.setStyleSheet(
            f"""
            QTableView#importerTable,
            QTableView#importerTable QHeaderView,
            QTableView#importerTable QHeaderView::section,
            QTableView#importerTable QLineEdit,
            QTableView#importerTable QComboBox,
            QTableView#importerTable QDateEdit {{
                font-size: {px}px;
            }}
            """
        )

        vertical_header = self.table.verticalHeader()
        vertical_header.setDefaultSectionSize(round(px * ROW_HEIGHT_EM))
        vertical_header.setFixedWidth(round(px * ROW_HEADER_WIDTH_EM))
        for column, width in enumerate(COLUMN_WIDTHS_EM):
            self.table.setColumnWidth(column, round(px * width))

        self._update_zoom_label()

    def _update_zoom_label(self):
        """Set the "Zoom N%" status text."""
        self.zoom_label.setText(self.tr("Zoom {0}%").format(self._zoom))

    def _copy_selection(self):
        """
        Copy selected cells to clipboard as tab separated text (Excel friendly).
        """
        indexes = self.table.selectionModel().selectedIndexes()
        indexes = [i for i in indexes if not self.model.is_placeholder(i.row())]
        if not indexes:
            return

        rows = sorted({i.row() for i in indexes})
        columns = sorted({i.column() for i in indexes})
        selected = {(i.row(), i.column()) for i in indexes}

        lines = [
            "\t".join(
                self.model.row_value(row, column) if (row, column) in selected else ""
                for column in range(columns[0], columns[-1] + 1)
            )
            for row in rows
        ]
        QGuiApplication.clipboard().setText("\n".join(lines))

    def _paste_clipboard(self):
        """
        Paste tab separated text from clipboard starting at current cell. Adds rows when needed.
        Values are not validated - invalid cells turn red.
        """
        text = QGuiApplication.clipboard().text()
        grid = self._parse_clipboard(text)
        if not grid:
            return

        current = self.table.currentIndex()
        start_row = current.row() if current.isValid() else len(self.model.rows())
        start_column = current.column() if current.isValid() else 0

        # Whole template rows (with header) always start at first column
        if self._is_header_line(grid[0]):
            grid = grid[1:]
            start_column = 0
        if not grid:
            return

        rows = [ImportRow(**vars(row)) for row in self.model.rows()]
        for offset, values in enumerate(grid):
            row_index = start_row + offset
            while row_index >= len(rows):
                rows.append(ImportRow())
            for column_offset, value in enumerate(values):
                column = start_column + column_offset
                if column < len(IMPORT_TEMPLATE_COLUMNS):
                    rows[row_index].set(column, value.strip())

        self.model.set_rows(rows)

        # Select pasted block
        last_row = start_row + len(grid) - 1
        last_column = min(
            start_column + max(len(values) for values in grid) - 1,
            len(IMPORT_TEMPLATE_COLUMNS) - 1,
        )
        selection = QItemSelection(
            self.model.index(start_row, start_column),
            self.model.index(last_row, last_column),
        )
        self.table.selectionModel().select(selection, QItemSelectionModel.ClearAndSelect)
        self.table.setCurrentIndex(self.model.index(start_row, start_column))

    def _focus_first_issue(self):
        """
        Move current cell to first invalid cell.
        """
        if not self._issues:
            return
        issue = self._issues[0]
        index = self.model.index(issue.row, issue.column)
        self.table.setCurrentIndex(index)
        self.table.scrollTo(index)
        self.table.setFocus()

    def _append_rows(self, rows: list[ImportRow]):
        """
        Add rows below existing (non blank) rows.

        Args:
            rows (list[ImportRow]): rows to add.
        """
        existing = [row for row in self.model.rows() if not row.is_blank()]
        self.model.set_rows(existing + rows)

    # helpers
    def _add_menu(self, menu_bar, text: str) -> QMenu:
        """Create a menu whose title follows the active language.

        Args:
            menu_bar (QMenuBar): menu bar.
            text (str): source title marked with QT_TRANSLATE_NOOP.

        Returns:
            QMenu: created menu.
        """
        menu = menu_bar.addMenu(self.tr(text))
        self._translatable.append((menu, text))
        return menu

    def _add_action(self, menu, text: str, slot, shortcut=None) -> QAction:
        """
        Create menu action.

        Args:
            menu (QMenu): menu.
            text (str): action text.
            slot (Callable): triggered slot.
            shortcut (optional): key sequence or list of sequences. Defaults to None.

        Returns:
            QAction: created action.
        """
        action = QAction(self.tr(text), self)
        self._translatable.append((action, text))
        if isinstance(shortcut, list):
            action.setShortcuts(shortcut)
        elif shortcut is not None:
            action.setShortcut(QKeySequence(shortcut))
        action.setShortcutContext(Qt.WindowShortcut)
        action.triggered.connect(slot)
        menu.addAction(action)
        return action

    def _ask_save_path(self, title: str, default_name: str) -> str | None:
        """
        Ask user where to save xlsx file.

        Args:
            title (str): dialog title.
            default_name (str): suggested file name.

        Returns:
            str | None: path with .xlsx extension or None when cancelled.
        """
        path, _ = QFileDialog.getSaveFileName(
            self, self.tr(title), default_name, self.tr("Excel (*.xlsx)")
        )
        if not path:
            return None
        if not path.lower().endswith(".xlsx"):
            path += ".xlsx"
        return path

    def _save(self, save_func, path: str):
        """
        Run save function and report result.

        Args:
            save_func (Callable): function writing file.
            path (str): saved file path.
        """
        try:
            save_func()
        except Exception as e:
            show_error(self, self.tr("Could not save file: {0}").format(e))
            return
        self.statusBar().showMessage(self.tr("Saved {0}.").format(Path(path).name), 5000)

    def _selected_rows(self) -> list[int]:
        """
        Rows selected as a whole (e.g. by clicking row number), without placeholder.

        Returns:
            list[int]: row indexes.
        """
        selection_model = self.table.selectionModel()
        if selection_model is None:
            return []
        return [
            index.row()
            for index in selection_model.selectedRows()
            if not self.model.is_placeholder(index.row())
        ]

    def _operation_options(self, row: int) -> list[str]:
        """operation type options for combo editor"""
        return operation_type_labels()

    @staticmethod
    def _relabel_operation(text: str) -> str:
        """
        Operation type in the active language, or the text unchanged when unknown.

        Args:
            text (str): cell value.

        Returns:
            str: cell value to show.
        """
        operation = parse_operation_type(text)
        return operation_type_label(operation) if operation else text

    def _main_options(self, row: int) -> list[str]:
        """main category options for combo editor"""
        return list(self._tree)

    def _new_row(self, column: int, value: str) -> ImportRow:
        """
        Row typed into placeholder, with default values for the rest: today's date,
        Expense, first main category and its first sub category.

        Args:
            column (int): column user typed into.
            value (str): typed value.

        Returns:
            ImportRow: new row.
        """
        row = ImportRow(
            date=datetime.now().strftime("%Y-%m-%d"),
            operation_type=operation_type_label(OperationType.EXPENSE),
            main_category=next(iter(self._tree), ""),
        )
        row.set(column, value)

        # Sub category follows main category (typed or default)
        if column != SUB_COL:
            subs = self._tree.get(row.main_category.strip(), {})
            row.sub_category = next(iter(subs), "")

        return row

    def _sub_options(self, row: int) -> list[str]:
        """
        Sub category options for row - subs of row's main category, or all subs.

        Args:
            row (int): row index.

        Returns:
            list[str]: sub category names.
        """
        main = self.model.row_value(row, MAIN_COL).strip()
        if main in self._tree:
            return list(self._tree[main])
        return list(dict.fromkeys(sub for subs in self._tree.values() for sub in subs))

    @staticmethod
    def _parse_clipboard(text: str) -> list[list[str]]:
        """
        Split clipboard text into rows and cells.

        Args:
            text (str): clipboard text.

        Returns:
            list[list[str]]: cell values.
        """
        if not text:
            return []
        lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
        while lines and not lines[-1].strip():
            lines.pop()
        return [line.split("\t") for line in lines]

    @staticmethod
    def _is_header_line(values: list[str]) -> bool:
        """True when pasted line is template header"""
        names = [v for v in values if v.strip()]
        return len(names) >= 3 and all(
            match_source(name, IMPORT_CONTEXT, IMPORT_TEMPLATE_COLUMNS) is not None
            for name in names
        )

    @staticmethod
    def _set_chip_state(chip: QLabel, state: str):
        """
        Set chip QSS state property and refresh style.

        Args:
            chip (QLabel): chip label.
            state (str): "", "bad" or "ok".
        """
        chip.setProperty("state", state)
        chip.style().unpolish(chip)
        chip.style().polish(chip)

    @staticmethod
    def _escape(text: str) -> str:
        """escape text for rich text label"""
        return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
