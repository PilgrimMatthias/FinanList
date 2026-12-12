import math, copy
from datetime import datetime
from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QWidget, QHBoxLayout, QCheckBox, QLabel, QLineEdit
from app.core.enums import OperationType
from app.core.utils import format_balance
from app.core import (
    TextInput,
    DateInput,
    MINUS_SIGN,
)
from ..models import OccurenceDesision
from ..enums import OccurenceAction
from .recurring_actions import OccurrenceIconButton


class OccurenceRow(QWidget):
    """
    Single occurrence row: checkbox, date, timeline, amount, reset and delete buttons.
    """

    selection_changed = Signal()
    amount_changed = Signal()
    delete_requested = Signal()
    restore_requested = Signal()

    def __init__(self, occurence_decision: OccurenceDesision, parent=None):
        super().__init__(parent)

        # here place variables used in class
        self.occurence_decision = occurence_decision
        self.transaction = occurence_decision.transaction

        self._init_view()

    def _init_view(self):
        """Build the row widgets and layout."""
        self.checkbox_widget = QCheckBox(self)
        self.checkbox_widget.setChecked(False)
        self.checkbox_widget.checkStateChanged.connect(self._on_check)

        self.date_input = DateInput(
            default_date=self.transaction.date.strftime("%Y-%m-%d")
        )

        self.timeline_label = QLabel(self)
        self.timeline_label.setObjectName("occurrenceTimeline")
        self.timeline_label.setText(self._set_timeline(self.transaction.date))
        self.timeline_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.amount_input = TextInput(
            parent=self,
            default_text=format_balance(self.transaction.amount),
            validate_number=True,
        )
        self.amount_input.text_input.textEdited.connect(self._on_amount_change)
        self.amount_input.text_input.setObjectName("amountInput")
        self.amount_input.text_input.setProperty("noSign", True)
        self.amount_input.text_input.setAlignment(
            Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
        )
        operation = self.transaction.operation_type
        sign = "+" if operation == OperationType.INCOME else MINUS_SIGN
        self.amount_input.set_amount_style(sign, operation.name.lower())

        self.reset_btn = OccurrenceIconButton(
            icon_name="reset",
            palette_key="text_secondary",
            object_name="occurrenceResetButton",
            tooltip="Reset amount",
            on_click=self.reset_amount,
            parent=self,
        )
        self.reset_btn.setProperty("iconOnly", True)

        self.delete_btn = OccurrenceIconButton(
            icon_name="trash",
            palette_key="danger",
            object_name="occurrenceDeleteButton",
            tooltip="Delete this occurrence",
            on_click=self._on_delete_btn_clicked,
            parent=self,
        )

        # Main layout
        main_layout = QHBoxLayout(self)
        main_layout.setSpacing(8)
        main_layout.setContentsMargins(15, 0, 0, 0)

        main_layout.addWidget(self.checkbox_widget)
        main_layout.addWidget(self.date_input)
        main_layout.addStretch()
        main_layout.addWidget(self.timeline_label)
        main_layout.addWidget(self.amount_input)
        main_layout.addWidget(self.reset_btn)
        main_layout.addSpacing(4)  # 12 px before the destructive button
        main_layout.addWidget(self.delete_btn)

    # ui manipulations
    def reset_amount(self):
        """Reset the amount input to the recurring amount."""
        self.amount_input.set_value(format_balance(self.transaction.amount))
        self._on_amount_change()

    def set_checked(self, checked: bool = False):
        """
        Set checkbox state and the matching action. A cancelled row stays cancelled.

        Args:
            checked (bool): True to accept the occurrence, False to skip it.
        """
        if self.is_cancelled():
            return

        self.checkbox_widget.setChecked(checked)
        self._sync_action()

    def cancel(self):
        """Mark the occurrence as deleted (OccurenceAction.CANCEL) and cross the row out."""
        self.occurence_decision.action = OccurenceAction.CANCEL
        self._set_checkbox_silently(False)
        self._apply_cancelled_style(True)

    def restore(self):
        """Bring a crossed-out occurrence back as checked (OccurenceAction.ACCEPT)."""
        self.occurence_decision.action = OccurenceAction.ACCEPT
        self._apply_cancelled_style(False)
        self._set_checkbox_silently(True)

    def _apply_cancelled_style(self, cancelled: bool):
        """
        Switch the row between the normal and the crossed-out (deleted) look.

        Args:
            cancelled (bool): True to cross the row out, False to restore it.
        """
        self.setProperty("cancelled", cancelled)
        self.timeline_label.setProperty("cancelled", "true" if cancelled else "false")
        self.timeline_label.setText(
            "deleted" if cancelled else self._set_timeline(self.transaction.date)
        )

        for widget in (self.checkbox_widget, self.date_input, self.amount_input, self.reset_btn):
            widget.setEnabled(not cancelled)

        if cancelled:
            self.delete_btn.set_icon("undo", "text_secondary", "Restore occurrence")
            self.delete_btn.setProperty("mode", "undo")
        else:
            self.delete_btn.set_icon("trash", "danger", "Delete this occurrence")
            self.delete_btn.setProperty("mode", "")

        for widget in (self, self.timeline_label, self.delete_btn):
            self._repolish(widget)

        # Fonts last: polishing re-applies QSS font rules
        sign_label = getattr(self.amount_input, "_sign_label", None)
        date_text = self.date_input.date_input.findChild(QLineEdit)  # QDateEdit paints through it
        for widget in (date_text, self.amount_input.text_input, sign_label):
            if widget is not None:
                self._set_strike_out(widget, cancelled)

    def _on_delete_btn_clicked(self):
        """Ask the card to delete the occurrence, or to restore it when crossed out."""
        if self.is_cancelled():
            self.restore_requested.emit()
        else:
            self.delete_requested.emit()

    def _on_check(self):
        """Sync the action with the checkbox and emit selection_changed."""
        self._sync_action()
        self.selection_changed.emit()

    def _on_amount_change(self):
        """Emit amount_changed."""
        self.amount_changed.emit()

    # helpers
    def get_transaction(self) -> OccurenceDesision:
        """
        Build the decision with the amount and date currently in the inputs.

        Returns:
            OccurenceDesision: Copy of the decision with edited values.
        """
        amount = self.amount_input.get_value()
        choosen_date = self.date_input.get_value()
        new_occ_decision = copy.deepcopy(self.occurence_decision)
        new_occ_decision.transaction.amount = amount
        new_occ_decision.transaction.date = choosen_date

        return new_occ_decision

    def is_checked(self) -> bool:
        """
        Check if the checkbox is checked.

        Returns:
            bool: Checkbox state.
        """
        return self.checkbox_widget.isChecked()

    def is_cancelled(self) -> bool:
        """
        Check if the occurrence was deleted.

        Returns:
            bool: True when the action is CANCEL.
        """
        return self.occurence_decision.action == OccurenceAction.CANCEL

    def _set_checkbox_silently(self, checked: bool):
        """
        Set the checkbox without emitting selection_changed.

        Args:
            checked (bool): New checkbox state.
        """
        self.checkbox_widget.blockSignals(True)
        self.checkbox_widget.setChecked(checked)
        self.checkbox_widget.blockSignals(False)

    def _repolish(self, widget: QWidget):
        """
        Re-evaluate QSS selectors after a dynamic property change.

        Args:
            widget (QWidget): Widget to repolish.
        """
        widget.style().unpolish(widget)
        widget.style().polish(widget)
        widget.update()

    def _set_strike_out(self, widget: QWidget, strike: bool):
        """
        Turn the strike-through font on or off for a widget.

        Args:
            widget (QWidget): Widget showing text.
            strike (bool): True to strike the text through.
        """
        font = widget.font()
        font.setStrikeOut(strike)
        widget.setFont(font)

    def _sync_action(self):
        """Write ACCEPT / SKIP into the decision from the checkbox state."""
        if self.is_cancelled():
            return

        self.occurence_decision.action = (
            OccurenceAction.ACCEPT if self.is_checked() else OccurenceAction.SKIP
        )

    def _set_timeline(self, date: datetime) -> str:
        """
        Build the relative "x days ago" text and set the overdue property.

        Args:
            date (datetime): Occurrence date.

        Returns:
            str: Timeline text.
        """
        today = datetime.today()

        difference = today - date

        self.timeline_label.setProperty(
            "overdue", "true" if difference.days > 30 else "false"
        )

        if difference.days == 0:
            return "today"
        elif difference.days == 1:
            return "yesterday"
        elif difference.days < 30:
            return f"{difference.days} days ago"
        elif difference.days / 365 < 1:
            timeline_text = ""

            months = math.floor(difference.days / 30)
            days_left = difference.days - months * 30

            # months
            timeline_text = f"{months} months"
            if months == 1:
                timeline_text = f"{months} month"

            # days
            if days_left > 0:
                timeline_text += " {0} {1} ago".format(
                    days_left, "day" if days_left == 1 else "days"
                )
            else:
                timeline_text += " ago"

            return timeline_text
        else:
            timeline_text = ""

            years = math.floor(difference.days / 365)
            months = math.floor((difference.days - years * 365) / 30)
            days = difference.days - years * 365 - months * 30

            # years
            timeline_text = f"{years} years"
            if years == 1:
                timeline_text = f"{years} year"

            # months
            if months == 0:
                timeline_text += ""
            elif months == 1:
                timeline_text += f" {months} month"
            else:
                timeline_text += f" {months} months"

            # days
            if days > 0:
                timeline_text += " {0} {1} ago".format(
                    days, "day" if days == 1 else "days"
                )
            else:
                timeline_text += " ago"

            return timeline_text
