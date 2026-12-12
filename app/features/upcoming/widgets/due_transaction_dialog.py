import copy

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDialog, QSizePolicy, QLabel, QVBoxLayout, QWidget, QFrame, QScrollArea
from app.config import DUE_TRANSACTION_DIALOG_HEIGHT, DUE_TRANSACTION_DIALOG_WIDTH
from app.core import PushButton, DialogFooter, show_error
from app.core.exceptions import ValidationError
from app.features.upcoming.enums import OccurenceAction
from app.features.transaction.service import TransactionService
from app.features.transaction.view import TransactionView
from ..models import RecurringTransactionDisplay
from ..service import UpcomingService
from .due_transaction_row import DueTransactionRow


class DueTransactionDialog(QDialog):
    """
    Due transactions dialog where the user reviews pending recurring occurrences:
    - confirm them (creates transactions and advances the recurring due date)
    - skip them (they show up again next time)
    - delete single occurrences (saved on Confirm)
    - edit, pause or delete the whole recurring transaction from the card "⋯" menu
    """

    def __init__(
        self,
        service: UpcomingService,
        transaction_service: TransactionService,
        parent=None,
    ):
        super().__init__(parent)

        # here place variables used in class
        self.service = service
        self.transaction_service = transaction_service
        self.sub_title_text = "You have {num_due} recurring {noun} due."
        self.due_transactions: list[RecurringTransactionDisplay] = []
        self.due_tr_rows: list[DueTransactionRow] = []

        self._init_view()

    def _init_view(self):
        """Build title, card list and footer."""
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        self.setFixedWidth(DUE_TRANSACTION_DIALOG_WIDTH)
        self.setFixedHeight(DUE_TRANSACTION_DIALOG_HEIGHT)

        # Title
        self.title_label = QLabel(self)
        self.title_label.setText("Pending recurring transactions")
        self.title_label.setObjectName("dueDialogTitle")
        self.title_label.setAlignment(Qt.AlignmentFlag.AlignLeft)

        # Sub title
        self.sub_title_label = QLabel(self)
        self.sub_title_label.setObjectName("dueDialogSubtitle")
        self.sub_title_label.setAlignment(Qt.AlignmentFlag.AlignLeft)

        # Due transaction cards
        scroll_area = QScrollArea(self)
        scroll_area.setWidgetResizable(True)
        scroll_area.setFrameShape(QFrame.NoFrame)
        scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        due_tr_widget = QWidget(self)
        scroll_area.setWidget(due_tr_widget)
        self.due_tr_layout = QVBoxLayout(due_tr_widget)
        self.due_tr_layout.setSpacing(16)
        self.due_tr_layout.setContentsMargins(24, 8, 24, 16)

        self.due_transactions = self.service.get_due_transactions(
            wallet_id=self.service.app_state.active_wallet_id
        )
        for due_transaction in self.due_transactions:
            card = self._create_card(due_transaction)
            self.due_tr_rows.append(card)
            self.due_tr_layout.addWidget(card)

        self.due_tr_layout.addStretch()

        # Footer
        self.select_all_btn = PushButton(
            text="Deselect all",
            width=130,
            font_size=9,
            alternate_look=True,
            on_click=self._select_all,
        )
        self.skip_all_btn = PushButton(
            text="Skip all",
            width=100,
            font_size=9,
            alternate_look=True,
            on_click=self._skip_transactions,
        )
        self.confirm_btn = PushButton(
            text="Confirm selected",
            width=190,
            font_size=9,
            on_click=self._confirm_selected,
        )

        footer = DialogFooter(self.skip_all_btn, self.confirm_btn, parent=self)
        footer.add_button(self.select_all_btn)
        # "Deselect all" sits on the left, before the stretch
        footer.buttons_layout.removeWidget(self.select_all_btn)
        footer.buttons_layout.insertWidget(0, self.select_all_btn)

        header = QWidget(self)
        header_layout = QVBoxLayout(header)
        header_layout.setSpacing(4)
        header_layout.setContentsMargins(24, 24, 24, 8)
        header_layout.addWidget(self.title_label)
        header_layout.addWidget(self.sub_title_label)

        # Main layout
        main_layout = QVBoxLayout(self)
        main_layout.setSpacing(0)
        main_layout.setContentsMargins(0, 0, 0, 0)

        main_layout.addWidget(header)
        main_layout.addWidget(scroll_area)
        main_layout.addWidget(footer)

        self._set_sub_title_label()
        self._set_select_btn_text()

    # ui manipulations
    def _set_sub_title_label(self):
        """Set the subtitle with the number of recurring transactions in the dialog."""
        num_due = len(self.due_tr_rows)

        self.sub_title_label.setText(
            self.sub_title_text.format(
                num_due=num_due, noun="transaction" if num_due == 1 else "transactions"
            )
        )

    def _set_select_btn_text(self):
        """Set Select/Deselect all text and the Confirm count from checked occurrences."""
        all_checked = [row for row in self.due_tr_rows if row.is_all_checked()]

        if len(all_checked) != len(self.due_tr_rows):
            self.select_all_btn.set_btn_text("Select all")
        else:
            self.select_all_btn.set_btn_text("Deselect all")

        checked_count = len(self._get_accepted())

        if checked_count > 0:
            self.confirm_btn.set_btn_text(f"Confirm selected ({checked_count})")
        else:
            self.confirm_btn.set_btn_text("Confirm selected")

    def _select_all(self):
        """Select or deselect all occurrences of every card."""
        all_checked = [row for row in self.due_tr_rows if row.is_all_checked()]
        checked = len(all_checked) != len(self.due_tr_rows)

        for row in self.due_tr_rows:
            row.set_occurences_checked(checked)

        self.select_all_btn.set_btn_text("Deselect all" if checked else "Select all")

    def _skip_transactions(self):
        """Close without saving: skipped and deleted occurrences are not written."""
        self.close()

    def _confirm_selected(self):
        """Save accepted occurrences and advance recurrings past accepted and deleted ones."""
        accepted = self._get_accepted()
        cancelled = [
            occ for row in self.due_tr_rows for occ in row.get_cancelled_transactions()
        ]

        if not accepted and not cancelled:
            return

        try:
            if accepted:
                self.service.confirm_transactions(occurence_decisions=accepted)

            self.service.advance_recurrings(
                recurrings=self.due_transactions,
                confirmed=accepted,
                cancelled=cancelled,
            )
        except ValidationError as e:
            show_error(self, str(e))
            return

        self.close()

    def _on_delete_recurring(self, recurring_id: int):
        """
        Delete the whole recurring transaction (already confirmed by the user).

        Args:
            recurring_id (int): Recurring transaction id.
        """
        try:
            self.service.delete_transactions([recurring_id])
        except ValidationError as e:
            show_error(self, str(e))
            return

        self._remove_card(recurring_id)

    def _on_pause_recurring(self, recurring_id: int):
        """
        Set the recurring transaction inactive and remove its card.

        Args:
            recurring_id (int): Recurring transaction id.
        """
        try:
            self.service.set_active(recurring_id, False)
        except ValidationError as e:
            show_error(self, str(e))
            return

        self._remove_card(recurring_id)

    def _on_edit_recurring(self, recurring_id: int):
        """
        Open the recurring editor, then rebuild the card from the database so a stale
        copy cannot overwrite the edit on Confirm.

        Args:
            recurring_id (int): Recurring transaction id.
        """
        card = self._find_card(recurring_id)
        if card is None:
            return

        current = card.rec_display.recurring
        dialog = TransactionView(
            parent=self,
            service=self.transaction_service,
            transaction=copy.deepcopy(current),
        )
        dialog.exec()

        fresh = next(
            (
                d
                for d in self.service.get_due_transactions(
                    wallet_id=self.service.app_state.active_wallet_id
                )
                if d.recurring.id == recurring_id
            ),
            None,
        )

        if fresh is None:
            self._remove_card(recurring_id)
            return

        if fresh.recurring == current:
            return  # editor closed without changes: keep the user's selections

        self._replace_card(card, fresh)

    def _remove_card(self, recurring_id: int):
        """
        Remove a card from the layout and the dialog state. Close when none are left.

        Args:
            recurring_id (int): Recurring transaction id.
        """
        card = self._find_card(recurring_id)
        if card is None:
            return

        self.due_tr_layout.removeWidget(card)
        card.deleteLater()
        self.due_tr_rows.remove(card)
        self.due_transactions = [
            d for d in self.due_transactions if d.recurring.id != recurring_id
        ]

        if not self.due_tr_rows:
            self.accept()
            return

        self._set_sub_title_label()
        self._set_select_btn_text()

    def _replace_card(self, card: DueTransactionRow, display: RecurringTransactionDisplay):
        """
        Replace a card and its dialog state with a freshly loaded recurring.

        Args:
            card (DueTransactionRow): Card to replace.
            display (RecurringTransactionDisplay): Fresh data for the card.
        """
        index = self.due_tr_layout.indexOf(card)
        new_card = self._create_card(display)

        self.due_tr_layout.removeWidget(card)
        card.deleteLater()
        self.due_tr_layout.insertWidget(index, new_card)

        self.due_tr_rows[self.due_tr_rows.index(card)] = new_card
        self.due_transactions = [
            display if d.recurring.id == display.recurring.id else d
            for d in self.due_transactions
        ]

        self._set_select_btn_text()

    # helpers
    def _create_card(self, display: RecurringTransactionDisplay) -> DueTransactionRow:
        """
        Create a card and connect its signals.

        Args:
            display (RecurringTransactionDisplay): Recurring with pending occurrences.

        Returns:
            DueTransactionRow: The connected card.
        """
        card = DueTransactionRow(recurring_display=display)
        card.selection_changed.connect(self._set_select_btn_text)
        card.edit_requested.connect(self._on_edit_recurring)
        card.pause_requested.connect(self._on_pause_recurring)
        card.delete_requested.connect(self._on_delete_recurring)
        return card

    def _find_card(self, recurring_id: int) -> DueTransactionRow | None:
        """
        Find the card of a recurring transaction.

        Args:
            recurring_id (int): Recurring transaction id.

        Returns:
            DueTransactionRow | None: The card, or None when it is not in the dialog.
        """
        return next(
            (row for row in self.due_tr_rows if row.get_recurring_id() == recurring_id),
            None,
        )

    def _get_accepted(self) -> list:
        """
        Collect checked occurrences with action ACCEPT from every card.

        Returns:
            list[OccurenceDesision]: Accepted occurrences.
        """
        return [
            occ
            for row in self.due_tr_rows
            for occ in row.get_checked_transactions()
            if occ.action == OccurenceAction.ACCEPT
        ]
