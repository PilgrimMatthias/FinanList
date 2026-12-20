from typing import Callable

from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtWidgets import QMenu, QPushButton, QToolButton, QWidget, QWidgetAction

from app.core.theme.palette import Palette, palette_signals
from app.core.widgets.svg_icon import svg_icon
from .confirm_delete_recurring_dialog import ConfirmDeleteRecurringDialog

ICON_SIZE = QSize(18, 18)
MENU_ICON_SIZE = QSize(16, 16)


class OccurrenceIconButton(QPushButton):
    """
    Square icon-only button for an occurrence row (reset amount, delete occurrence).
    """

    def __init__(
        self,
        icon_name: str,
        palette_key: str,
        object_name: str,
        tooltip: str,
        on_click: Callable[[], None] | None = None,
        parent: QWidget | None = None,
    ):
        super().__init__(parent)

        # here place variables used in class
        self.icon_name = icon_name
        self.palette_key = palette_key
        self.object_name = object_name
        self.tooltip = tooltip
        self.on_click = on_click

        self._init_view()

    def _init_view(self):
        """Set size, icon, accessibility texts and click handler."""
        self.setObjectName(self.object_name)
        self.setFixedSize(36, 36)
        self.setIconSize(ICON_SIZE)
        self.setToolTip(self.tooltip)
        self.setAccessibleName(self.tooltip)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._refresh_icon()

        if self.on_click:
            self.clicked.connect(self.on_click)

        palette_signals.changed.connect(lambda _theme: self._refresh_icon())

    # ui manipulations
    def set_icon(self, icon_name: str, palette_key: str, tooltip: str):
        """
        Swap the icon, its colour and the tooltip (e.g. trash → undo).

        Args:
            icon_name (str): Icon template name in the UI icon folder.
            palette_key (str): Palette key for the icon colour.
            tooltip (str): Tooltip and accessible name.
        """
        self.icon_name = icon_name
        self.palette_key = palette_key
        self.tooltip = tooltip
        self.setToolTip(tooltip)
        self.setAccessibleName(tooltip)
        self._refresh_icon()

    def _refresh_icon(self):
        """Recolour the icon with the current theme colour."""
        self.setIcon(svg_icon(self.icon_name, Palette.hex(self.palette_key)))


class RecurringMenuButton(QToolButton):
    """
    "⋯" button in the due transaction card header with Edit / Pause / Delete actions.

    `delete_requested` is emitted only after the user confirms in ConfirmDeleteRecurringDialog.
    """

    edit_requested = Signal()
    pause_requested = Signal()
    delete_requested = Signal()

    def __init__(
        self,
        name: str,
        interval: str,
        amount_text: str,
        operation: str,
        pending_count: Callable[[], int],
        parent: QWidget | None = None,
    ):
        super().__init__(parent)

        # here place variables used in class
        self.name = name
        self.interval = interval
        self.amount_text = amount_text
        self.operation = operation
        self.pending_count = pending_count

        self._init_view()

    def _init_view(self):
        """Build the button and its popup menu."""
        self.setObjectName("recurringMoreButton")
        self.setFixedSize(32, 32)
        self.setIconSize(ICON_SIZE)
        self.setToolTip(self.tr("More actions"))
        self.setAccessibleName(self.tr("More actions"))
        self.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        self.menu_widget = QMenu(self)
        self.menu_widget.setObjectName("recurringMenu")

        self.edit_action = self.menu_widget.addAction(self.tr("Edit recurring…"))
        self.edit_action.triggered.connect(self.edit_requested.emit)

        self.pause_action = self.menu_widget.addAction(self.tr("Pause (set inactive)"))
        self.pause_action.triggered.connect(self.pause_requested.emit)

        self.menu_widget.addSeparator()

        # QSS cannot colour a single QAction, so the red item is a QWidgetAction
        self.delete_item = QPushButton("  " + self.tr("Delete recurring…"))
        self.delete_item.setObjectName("menuDangerItem")
        self.delete_item.setIconSize(MENU_ICON_SIZE)
        self.delete_item.setCursor(Qt.CursorShape.PointingHandCursor)
        self.delete_item.clicked.connect(self._on_delete_clicked)

        delete_action = QWidgetAction(self.menu_widget)
        delete_action.setDefaultWidget(self.delete_item)
        self.menu_widget.addAction(delete_action)

        self.setMenu(self.menu_widget)

        self._refresh_icons()
        palette_signals.changed.connect(lambda _theme: self._refresh_icons())

    # ui manipulations
    def set_amount_text(self, amount_text: str):
        """
        Update the amount shown in the confirmation dialog.

        Args:
            amount_text (str): Signed amount with currency, e.g. "−10,00 EUR".
        """
        self.amount_text = amount_text

    def _on_delete_clicked(self):
        """Close the menu, ask for confirmation and emit delete_requested on accept."""
        self.menu_widget.close()

        dialog = ConfirmDeleteRecurringDialog(
            name=self.name,
            interval=self.interval,
            amount_text=self.amount_text,
            operation=self.operation,
            pending=self.pending_count(),
            parent=self.window(),
        )
        if dialog.exec():
            self.delete_requested.emit()

    def _refresh_icons(self):
        """Recolour the button and menu icons with the current theme colours."""
        muted = Palette.hex("text_secondary")
        self.setIcon(svg_icon("more", Palette.hex("accent")))
        self.edit_action.setIcon(svg_icon("edit", muted))
        self.pause_action.setIcon(svg_icon("pause", muted))
        self.delete_item.setIcon(svg_icon("trash", Palette.hex("danger")))
