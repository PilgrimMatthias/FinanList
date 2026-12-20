from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from app.core import ExpandToggleButton, HLine, PushButton
from app.core.enums import Currency, OperationType
from app.database.models import RecurringTransaction

from ..models import OccurenceDesision, RecurringTransactionDisplay
from .occurence_row import OccurenceRow
from .recurring_actions import RecurringMenuButton
from app.core.localization import recurrence_label
from .recurring_actions import OccurrenceIconButton


class DueTransactionRow(QFrame):
    """
    Card with all pending occurrences of one recurring transaction.

    Header holds the title, interval, amount and the "⋯" menu (edit / pause / delete
    recurring). Each occurrence row can be accepted, skipped or deleted (cancelled).
    """

    selection_changed = Signal()
    edit_requested = Signal(int)
    pause_requested = Signal(int)
    delete_requested = Signal(int)

    ROW_LIMIT = 10
    COLLAPSE_THRESHOLD = 30

    def __init__(self, recurring_display: RecurringTransactionDisplay, parent=None):
        super().__init__(parent)

        # here place variables used in class
        self.rec_display = recurring_display
        self._occurrences = recurring_display.occurrences

        # Single source of truth: indices of checked occurrences (checked by default)
        self._checked: set[int] = set(range(len(self._occurrences)))
        # Indices of deleted (OccurenceAction.CANCEL) occurrences
        self._cancelled: set[int] = set()
        self.occurences_rows: list[OccurenceRow] = []
        self._rendered = False

        self._init_view()

    def _init_view(self):
        """Build header, buttons row and the occurrence list."""
        self.setObjectName("dueTransactionRow")
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Maximum)

        recurring = self.rec_display.recurring

        # Title row
        title_widget = QWidget(self)
        title_layout = QHBoxLayout(title_widget)
        title_layout.setSpacing(5)
        title_layout.setContentsMargins(0, 0, 0, 5)

        self.expand_btn = ExpandToggleButton(on_click=self._is_collapsed)
        self.expand_btn.set_expanded(True)

        self.title_label = QLabel(self)
        self.title_label.setObjectName("dueRowTitle")
        self.title_label.setText(recurring.title)

        self.interval_label = QLabel(self)
        self.interval_label.setObjectName("dueRowInterval")
        self.interval_label.setText(recurrence_label(recurring.recurrence_interval))

        self.amount_label = QLabel(self)
        self.amount_label.setText(
            self._set_amount(
                recurring=recurring,
                currency=self.rec_display.currency,
                amount=recurring.amount * len(self._occurrences),
            )
        )
        self.amount_label.setObjectName("dueRowAmount")
        self.amount_label.setProperty(
            "operation", recurring.operation_type.name.lower()
        )

        self.more_btn = RecurringMenuButton(
            name=recurring.title,
            interval=recurrence_label(recurring.recurrence_interval),
            amount_text=self._format_amount(
                recurring, self.rec_display.currency, recurring.amount
            ),
            operation=recurring.operation_type.name.lower(),
            pending_count=self.pending_count,
            parent=self,
        )
        self.more_btn.edit_requested.connect(
            lambda: self.edit_requested.emit(self.get_recurring_id())
        )
        self.more_btn.pause_requested.connect(
            lambda: self.pause_requested.emit(self.get_recurring_id())
        )
        self.more_btn.delete_requested.connect(
            lambda: self.delete_requested.emit(self.get_recurring_id())
        )

        title_layout.addWidget(self.expand_btn)
        title_layout.addWidget(self.title_label)
        title_layout.addWidget(self.interval_label)
        title_layout.addStretch()
        title_layout.addWidget(self.amount_label)
        title_layout.addSpacing(8)
        title_layout.addWidget(self.more_btn)

        # Buttons row
        buttons_widget = QWidget(self)
        buttons_layout = QHBoxLayout(buttons_widget)
        buttons_layout.setSpacing(5)
        buttons_layout.setContentsMargins(10, 5, 5, 5)

        self.count_label = QLabel(self)
        self.count_label.setObjectName("dueRowCount")
        self._update_count_label()

        self.confirm_all_btn = PushButton(
            text=self.tr("Select all"),
            width=100,
            height=32,
            font_size=8,
            alternate_look=True,
            on_click=self._confirm_all,
        )
        self.skip_all_btn = PushButton(
            text=self.tr("Clear"),
            width=80,
            height=32,
            font_size=8,
            alternate_look=True,
            object_name="dueSkipButton",
            on_click=self._skip_all,
        )

        self.reset_all_btn = OccurrenceIconButton(
            icon_name="reset",
            palette_key="text_secondary",
            object_name="occurrenceResetButton",
            tooltip=self.tr("Reset amount"),
            on_click=self.reset_all,
            parent=self,
        )
        self.reset_all_btn.setProperty("iconOnly", True)

        self.review_btn = PushButton(
            text=self.tr("Review"),
            width=90,
            height=32,
            font_size=8,
            alternate_look=False,
            on_click=self._on_review_click,
        )
        self.review_btn.setVisible(False)

        buttons_layout.addWidget(self.count_label)
        buttons_layout.addStretch()
        buttons_layout.addWidget(self.confirm_all_btn)
        buttons_layout.addWidget(self.skip_all_btn)
        buttons_layout.addWidget(self.reset_all_btn)
        buttons_layout.addWidget(self.review_btn)

        # Summary (shown instead of rows for capped groups)
        self._summary_widget = QLabel("")
        self._summary_widget.setObjectName("dueRowSummary")
        self._summary_widget.setContentsMargins(10, 10, 0, 0)
        self._summary_widget.hide()

        # Scroll area holding occurrence rows
        self.scroll_area = InnerScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setFrameShape(QFrame.NoFrame)
        self.scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.scroll_area.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.scroll_area.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)

        self.occurences_widget = QWidget(self)
        self.scroll_area.setWidget(self.occurences_widget)
        self.occurences_layout = QVBoxLayout(self.occurences_widget)
        self.occurences_layout.setSpacing(5)
        self.occurences_layout.setContentsMargins(5, 5, 5, 0)

        # Small groups render immediately; large groups collapse behind "Review"
        if len(self._occurrences) < self.COLLAPSE_THRESHOLD:
            self._render_rows()
            self._apply_scroll_height()
            self._summary_widget.setText(self._set_summary_text())
        else:
            self.scroll_area.hide()
            self.expand_btn.set_expanded(False)
            self.review_btn.show()
            self._summary_widget.setText(self._set_summary_text())
            self._summary_widget.show()

        self.hline_1 = HLine()
        self.hline_2 = HLine()

        # Main layout
        main_layout = QVBoxLayout(self)
        main_layout.setSpacing(0)
        main_layout.setContentsMargins(10, 10, 10, 10)

        main_layout.addWidget(title_widget)
        main_layout.addWidget(self.hline_1)
        main_layout.addWidget(buttons_widget)
        main_layout.addWidget(self.hline_2)
        main_layout.addWidget(self._summary_widget)
        main_layout.addWidget(self.scroll_area)

    # ui manipulations
    def reset_all(self):
        """Reset the amount of every remaining occurrence."""
        for row in self.occurences_rows:
            if not row.is_cancelled():
                row.reset_amount()

    def set_occurences_checked(self, checked: bool):
        """
        Check or uncheck all remaining occurrences (dialog-level Select all).

        Args:
            checked (bool): New checked state.
        """
        self._set_all_checked(checked)

    def _render_rows(self):
        """Build occurrence row widgets and sync their checkbox to self._checked."""
        if self._rendered:
            return

        for idx, occ_decision in enumerate(self._occurrences):
            row = OccurenceRow(occurence_decision=occ_decision)
            row.set_checked(idx in self._checked)

            row.selection_changed.connect(lambda i=idx: self._on_row_toggled(i))
            row.amount_changed.connect(self._on_row_amount_change)
            row.delete_requested.connect(lambda i=idx: self._on_row_delete(i))
            row.restore_requested.connect(lambda i=idx: self._on_row_restore(i))
            self.occurences_rows.append(row)
            self.occurences_layout.addWidget(row)

            if idx < len(self._occurrences) - 1:
                self.occurences_layout.addWidget(HLine())

        self._rendered = True

    def _apply_scroll_height(self):
        """Fit the scroll area to its rows, capped at ROW_LIMIT rows."""
        self.occurences_widget.adjustSize()
        content_h = self.occurences_widget.sizeHint().height()
        cap_h = self._calc_max_height(self.occurences_layout, self.ROW_LIMIT)
        self.scroll_area.setFixedHeight(min(content_h, cap_h))

    def _on_row_toggled(self, idx: int):
        """
        Update selection state after a row checkbox changed.

        Args:
            idx (int): Occurrence index.
        """
        if self.occurences_rows[idx].is_checked():
            self._checked.add(idx)
        else:
            self._checked.discard(idx)

        self._update_count_label()
        self._on_row_amount_change()
        self.selection_changed.emit()

    def _on_row_delete(self, idx: int):
        """
        Delete (cancel) one occurrence: the row stays, crossed out. It is saved
        when the dialog is confirmed.

        Args:
            idx (int): Occurrence index.
        """
        self.occurences_rows[idx].cancel()
        self._cancelled.add(idx)
        self._checked.discard(idx)

        self._update_count_label()
        self._on_row_amount_change()
        self.selection_changed.emit()

    def _on_row_restore(self, idx: int):
        """
        Restore a crossed-out occurrence as checked.

        Args:
            idx (int): Occurrence index.
        """
        self.occurences_rows[idx].restore()
        self._cancelled.discard(idx)
        self._checked.add(idx)

        self._update_count_label()
        self._on_row_amount_change()
        self.selection_changed.emit()

    def _confirm_all(self):
        """Check every remaining occurrence in this group."""
        self._set_all_checked(True)

    def _skip_all(self):
        """Uncheck every occurrence in this group."""
        self._set_all_checked(False)

    def _set_all_checked(self, checked: bool):
        """
        Set the checked state of all remaining occurrences.

        Args:
            checked (bool): New checked state.
        """
        self._checked = set(self._active_indices()) if checked else set()
        if self._rendered:
            for i, row in enumerate(self.occurences_rows):
                row.set_checked(i in self._checked)
        self._update_count_label()
        self._on_row_amount_change()
        self.selection_changed.emit()

    def _is_collapsed(self):
        """Toggle the occurrence list from the expand button."""
        if not self._rendered:
            self._on_review_click()
            return

        self.expand_btn.toggle()
        self.scroll_area.setVisible(self.expand_btn.is_expanded())

        show = self.scroll_area.isHidden()
        self.review_btn.setText(self.tr("Collapse") if not show else self.tr("Review"))
        self._summary_widget.setVisible(show)

    def _on_review_click(self):
        """Render rows on first use and toggle between rows and summary."""
        if not self._rendered:
            self._render_rows()
            self._apply_scroll_height()

        show = self.scroll_area.isHidden()
        self.scroll_area.setVisible(show)
        self._summary_widget.setVisible(not show)
        self.expand_btn.set_expanded(show)
        self.review_btn.setText(self.tr("Collapse") if show else self.tr("Review"))

    def _on_row_amount_change(self):
        """Recalculate the header amount from checked rows."""
        if not self._rendered:
            return

        amount = 0
        for row in self.occurences_rows:
            if row.is_checked():
                amount += row.get_transaction().transaction.amount

        self.amount_label.setText(
            self._set_amount(
                recurring=self.rec_display.recurring,
                currency=self.rec_display.currency,
                amount=amount,
            )
        )

    def _update_count_label(self):
        """Show "N occurrences · M selected" for the remaining occurrences."""
        total = self.pending_count()
        selected = len(self._checked)
        self.count_label.setText(
            self.tr("%n occurrence(s)", "", total)
            + " · "
            + self.tr("{0} selected").format(selected)
        )

    # helpers
    def get_checked_transactions(self) -> list[OccurenceDesision]:
        """
        Get checked occurrences with the values edited in their rows.

        Returns:
            list[OccurenceDesision]: Checked, not cancelled occurrences.
        """
        return [
            row.get_transaction()
            for row in self.occurences_rows
            if row.is_checked() and not row.is_cancelled()
        ]

    def get_cancelled_transactions(self) -> list[OccurenceDesision]:
        """
        Get occurrences deleted with the trash button.

        Returns:
            list[OccurenceDesision]: Occurrences with OccurenceAction.CANCEL.
        """
        return [self._occurrences[i] for i in sorted(self._cancelled)]

    def pending_count(self) -> int:
        """
        Count occurrences that were not deleted.

        Returns:
            int: Number of remaining occurrences.
        """
        return len(self._occurrences) - len(self._cancelled)

    def is_all_checked(self) -> bool:
        """
        Check if every remaining occurrence is checked.

        Returns:
            bool: True when all remaining occurrences are checked.
        """
        return len(self._checked) == self.pending_count()

    def get_recurring_id(self) -> int:
        """
        Get the recurring transaction id of this card.

        Returns:
            int: Recurring transaction id.
        """
        return self.rec_display.recurring.id

    def _active_indices(self) -> list[int]:
        """
        Get indices of occurrences that were not deleted.

        Returns:
            list[int]: Occurrence indices.
        """
        return [i for i in range(len(self._occurrences)) if i not in self._cancelled]

    def _calc_max_height(self, layout: QVBoxLayout, row_limit: int) -> int:
        """
        Height of exactly `row_limit` rows plus separators and margins.

        Args:
            layout (QVBoxLayout): Layout holding the rows.
            row_limit (int): Number of rows to fit.

        Returns:
            int: Height in px.
        """
        if not self.occurences_rows:
            return 0

        row_h = self.occurences_rows[0].sizeHint().height()

        line_h = 1
        if layout.count() > 1:
            second = layout.itemAt(1).widget()
            if second is not None:
                line_h = second.sizeHint().height()

        spacing = layout.spacing()
        margins = layout.contentsMargins()
        element_count = row_limit + (row_limit - 1)

        return int(
            row_limit * row_h
            + (row_limit - 1) * line_h
            + (element_count - 1) * spacing
            + margins.top()
            + margins.bottom()
        )

    def _set_amount(
        self, recurring: RecurringTransaction, currency: Currency, amount: float = None
    ) -> str:
        """
        Header amount text, or "Nothing selected" when no row is checked.

        Args:
            recurring (RecurringTransaction): Recurring transaction.
            currency (Currency): Wallet currency.
            amount (float): Sum of the checked amounts.

        Returns:
            str: Amount text.
        """
        if len(self._checked) == 0:
            return self.tr("Nothing selected")
        return self._format_amount(recurring, currency, amount or recurring.amount)

    def _format_amount(
        self, recurring: RecurringTransaction, currency: Currency, amount: float
    ) -> str:
        """
        Format a signed amount with currency, e.g. "−10,00 EUR".

        Args:
            recurring (RecurringTransaction): Recurring transaction (for the sign).
            currency (Currency): Wallet currency.
            amount (float): Amount to format.

        Returns:
            str: Formatted amount.
        """
        sign = "+" if recurring.operation_type == OperationType.INCOME else "−"
        return f"{sign}{amount:,.2f} {currency.name}".replace(",", " ").replace(
            ".", ","
        )

    def _set_summary_text(self) -> str:
        """
        Date range text shown for collapsed groups.

        Returns:
            str: "dd.mm.yyyy" or "dd.mm.yyyy -> dd.mm.yyyy".
        """
        dates = [t.date for t in self._occurrences]
        min_date = min(dates)
        max_date = max(dates)
        # Handles both datetime and ISO-string dates
        fmt = lambda d: d.strftime("%d.%m.%Y") if hasattr(d, "strftime") else str(d)

        if len(dates) == 1:
            return f"{fmt(min_date)}"
        return f"{fmt(min_date)} -> {fmt(max_date)}"


class InnerScrollArea(QScrollArea):
    """Scroll area that hands wheel events to its parent when at a scroll limit,
    so nesting inside another scroll area doesn't trap the user."""

    def wheelEvent(self, event):
        """
        Pass the wheel event on to the parent at the top or bottom limit.

        Args:
            event (QWheelEvent): Wheel event.
        """
        bar = self.verticalScrollBar()
        at_top = bar.value() == bar.minimum()
        at_bottom = bar.value() == bar.maximum()
        scrolling_up = event.angleDelta().y() > 0

        if (at_top and scrolling_up) or (at_bottom and not scrolling_up):
            event.ignore()
            return

        super().wheelEvent(event)
