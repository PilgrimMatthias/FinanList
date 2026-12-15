from dataclasses import replace
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QSizePolicy,
    QLabel,
    QVBoxLayout,
    QHBoxLayout,
    QWidget,
    QScrollArea,
    QFrame,
)
from ..service import WalletService
from app.database.models import Wallet
from enum import StrEnum
from app.core import (
    Frame,
    TextInput,
    PushButton,
    ComboBox,
    HLine,
    SegmentedControl,
    show_error,
    DialogFooter,
    MINUS_SIGN,
)
from app.core.utils import format_balance
from app.core.enums import Currency
from app.config import (
    WALLET_DIALOG_WIDTH,
    WALLET_DIALOG_HEIGHT,
)
from app.core.exceptions import AppError, ValidationError
from ..models import WalletSummary
from app.core.localization import Retranslatable


class DialogType(StrEnum):
    CREATE = "CREATE"
    EDIT = "EDIT"


# Windows offered by the "Suggest from last N months" control.
SUGGESTION_WINDOWS = [(3, "3"), (6, "6"), (12, "12")]
DEFAULT_WINDOW = 6


class WalletFormDialog(Retranslatable, QDialog):
    """# Wallet Form Dialog

    Dialog used for creation of editing wallets.

    Wallet consist of:
    - Name
    - Currency
    - Initial balance
    - Monthly plan (net salary, everyday spending) used by the forecast
    - Forecast floor: lowest balance the user wants to keep (red line in Forecast)

    Everyday spending is only the part that is NOT scheduled. The forecast
    adds scheduled bills and transfers separately, so including them here
    would count them twice.
    """

    def __init__(self, service: WalletService, wallet: Wallet = None, parent=None):
        super().__init__(parent)

        self.service = service
        self.wallet = wallet
        self.dialog_type = DialogType.CREATE
        self.suggestion = None
        # Average monthly scheduled outflow, refreshed with the window.
        # Needed by the summary, which otherwise only sees everyday spending.
        self.recurring_outflow = 0.0
        self._no_history = False

        if self.wallet:
            self.dialog_type = DialogType.EDIT

        self.init_dialog()

    def init_dialog(self):
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        self.setFixedWidth(WALLET_DIALOG_WIDTH)
        self.setFixedHeight(WALLET_DIALOG_HEIGHT)

        # Title
        self.title_label = QLabel(self)
        self.title_label.setObjectName("transactionLabel")
        self.title_label.setAlignment(Qt.AlignmentFlag.AlignLeft)

        # Logo
        inputs_frame = Frame(self, add_stylesheet=False)
        input_layout = QVBoxLayout(inputs_frame)
        input_layout.setSpacing(4)
        input_layout.setContentsMargins(0, 0, 14, 0)  # gutter for the scrollbar

        # Transaction name input
        self.name_input = TextInput(
            parent=self,
            default_text=self._set_name(),
        )

        # Currency input
        self.currency_input = ComboBox(
            parent=self,
            values=[
                (currency.value, "{0} · {1}".format(currency.name, currency.value))
                for currency in Currency
            ],
            default_value=self._set_currency(),
            on_change=self._update_summary,
        )
        if self.dialog_type == DialogType.EDIT:
            self.currency_input.setEnabled(False)

        # Balance input
        self.in_balance_input = TextInput(
            parent=self,
            placeholder="0,00",
            validate_number=True,
            default_text=self._set_initial_balance(),
        )

        # --- Monthly plan ------------------------------------------------
        self.month_control = SegmentedControl(
            values=SUGGESTION_WINDOWS,
            default_value=DEFAULT_WINDOW,
            label_position="left",
            on_change=self._refresh_suggestions,
        )

        self.net_salary_edit = TextInput(
            self,
            default_text=self._set_net_salary(),
            validate_number=True,
        )
        self.net_salary_edit.text_input.textEdited.connect(self._update_summary)

        self.income_hint, self.income_hint_label, self.income_hint_btn = (
            self._create_hint_row(on_use=self._use_income_suggestion)
        )

        self.expenses_edit = TextInput(
            self,
            default_text=self._set_everyday_spending(),
            validate_number=True,
        )
        self.expenses_edit.toggle_error(False)
        for amount_field in (self.in_balance_input, self.net_salary_edit, self.expenses_edit):
            amount_field.set_amount_style()
        self.month_control.label.setObjectName("formSectionLabel")
        self.expenses_edit.text_input.textEdited.connect(self._update_summary)

        self.expenses_hint, self.expenses_hint_label, self.expenses_hint_btn = (
            self._create_hint_row(on_use=self._use_expense_suggestion)
        )

        summary_widget = QWidget(self)
        summary_widget.setObjectName("profileSummary")
        summary_layout = QHBoxLayout(summary_widget)
        summary_layout.setSpacing(16)
        summary_layout.setContentsMargins(16, 14, 16, 14)

        left_month_widget = QWidget(self)
        left_month_layout = QVBoxLayout(left_month_widget)
        left_month_layout.setSpacing(5)
        left_month_layout.setContentsMargins(0, 0, 0, 0)

        self.left_title = left_title = QLabel(self)
        left_title.setObjectName("leftMonthTitle")

        self.left_amount = QLabel(self)
        self.left_amount.setObjectName("leftMonthAmount")

        left_month_layout.addWidget(left_title)
        left_month_layout.addWidget(self.left_amount)

        savings_rate_widget = QWidget(self)
        savings_rate_layout = QVBoxLayout(savings_rate_widget)
        savings_rate_layout.setSpacing(5)
        savings_rate_layout.setContentsMargins(0, 0, 0, 0)

        self.savings_title = savings_title = QLabel(self)
        savings_title.setObjectName("savingsRateLabel")

        self.savings_rate_amount = QLabel(self)
        self.savings_rate_amount.setObjectName("savingsRateAmount")

        savings_rate_layout.addWidget(savings_title)
        savings_rate_layout.addWidget(self.savings_rate_amount)

        summary_layout.addWidget(left_month_widget)
        summary_layout.addWidget(savings_rate_widget)

        input_layout.addWidget(self.name_input)
        input_layout.addWidget(self.currency_input)
        input_layout.addWidget(self.in_balance_input)
        input_layout.addWidget(self.month_control)
        input_layout.addWidget(self.net_salary_edit)
        input_layout.addWidget(self.income_hint)
        input_layout.addWidget(self.expenses_edit)
        input_layout.addWidget(self.expenses_hint)
        input_layout.addWidget(summary_widget)

        # --- Forecast floor ----------------------------------------------
        self.floor_section_label = floor_section_label = QLabel(self)
        floor_section_label.setObjectName("formSectionLabel")

        self.floor_input = TextInput(
            self,
            default_text=self._set_forecast_floor(),
            validate_number=True,
        )
        self.floor_input.set_amount_style()
        self.floor_input.toggle_error(False)

        input_layout.addSpacing(12)
        input_layout.addWidget(floor_section_label)
        input_layout.addWidget(self.floor_input)

        self.cancel_btn = PushButton(
            object_name="dangerButton",
            width=100,
            on_click=self.close,
        )

        self.create_btn = PushButton(
            width=90,
            object_name="primaryButton",
            on_click=self._create_or_save,
        )

        # Form body
        body = QWidget(self)
        body_layout = QVBoxLayout(body)
        body_layout.setSpacing(16)
        body_layout.setContentsMargins(24, 24, 10, 8)
        body_layout.addWidget(self.title_label)

        # The form is taller than the dialog with the floor section - scroll it
        scroll_area = QScrollArea(self)
        scroll_area.setWidgetResizable(True)
        scroll_area.setFrameShape(QFrame.Shape.NoFrame)
        scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll_area.setObjectName("settingsScrollArea")
        scroll_area.setWidget(inputs_frame)
        body_layout.addWidget(scroll_area, 1)

        # Main layout
        main_layout = QVBoxLayout(self)
        main_layout.setSpacing(0)
        main_layout.setContentsMargins(0, 0, 0, 0)

        # Add widgets
        main_layout.addWidget(body)
        main_layout.addWidget(DialogFooter(self.cancel_btn, self.create_btn, parent=self))

        self.retranslate_ui()
        self._init_suggestions()
        self._update_summary()

    def retranslate_ui(self) -> None:
        """Set every text of the form in the active language."""
        self.title_label.setText(self.tr("New wallet") if not self.wallet else self.tr("Edit wallet"))
        self.name_input.set_label(self.tr("Name"))
        self.name_input.set_placeholder(self.tr("Enter wallet name"))
        self.currency_input.set_label(self.tr("Currency"))
        self.currency_input.set_placeholder(self.tr("Choose currency"))
        self.in_balance_input.set_label(self.tr("Initial balance"))
        self.month_control.set_text(self.tr("Monthly plan"))
        if self._no_history:
            self.month_control.set_sub_text(self.tr("Not enough history to suggest from"))
            self.month_control.set_end_text("")
        else:
            self.month_control.set_sub_text(self.tr("Suggest from last"))
            self.month_control.set_end_text(self.tr("months"))
        self.net_salary_edit.set_label(self.tr("Planned monthly income"))
        self.expenses_edit.set_label(self.tr("Everyday spending"))
        self.expenses_edit.set_helper_text(self.tr("Monthly, excluding scheduled bills and transfers"))
        self.left_title.setText(self.tr("Left each month"))
        self.savings_title.setText(self.tr("Savings rate"))
        self.floor_section_label.setText(self.tr("Forecast"))
        self.floor_input.set_label(self.tr("Balance floor"))
        self.floor_input.set_placeholder(self.tr("Not set"))
        self.floor_input.set_helper_text(
            self.tr("The lowest balance you want to keep. Forecast draws it as a red line and flags months that would fall below it. Leave empty to turn it off.")
        )
        self.income_hint_btn.setText(self.tr("Use"))
        self.expenses_hint_btn.setText(self.tr("Use"))
        self._update_hint_texts()
        self.cancel_btn.setText(self.tr("Cancel"))
        self.create_btn.setText(
            self.tr("Create") if self.dialog_type == DialogType.CREATE else self.tr("Save")
        )

    # Setters for inputs
    def _set_name(self):
        """Set name for wallet input - if wallet provided"""
        if self.dialog_type == DialogType.EDIT and self.wallet is not None:
            return self.wallet.name
        return None

    def _set_currency(self):
        """Set currency for wallet - if wallet provided"""
        if self.dialog_type == DialogType.EDIT and self.wallet is not None:
            return "{0} · {1}".format(
                self.wallet.currency.name, self.wallet.currency.value
            )
        return None

    def _set_initial_balance(self):
        """Set initial balance for wallet - if wallet provided"""
        if self.dialog_type == DialogType.EDIT and self.wallet is not None:
            return self._format_amount(self.wallet.initial_balance)
        return None

    def _set_net_salary(self):
        """Set net salary for wallet - if wallet provided"""
        if self.dialog_type == DialogType.EDIT and self.wallet is not None:
            return self._format_amount(self.wallet.net_salary_monthly)
        return None

    def _set_everyday_spending(self):
        """Set everyday spending for wallet - if wallet provided"""
        if self.dialog_type == DialogType.EDIT and self.wallet is not None:
            return self._format_amount(self.wallet.everyday_spending_monthly)
        return None

    def _set_forecast_floor(self):
        """Set forecast floor for wallet - if wallet provided and the floor is set"""
        if self.dialog_type == DialogType.EDIT and self.wallet is not None:
            return self._format_amount(self.wallet.forecast_floor)
        return None

    @staticmethod
    def _format_amount(value):
        """Format a nullable amount for a text input. None stays empty."""
        if value is None:
            return None
        return f"{value:,.2f}".replace(",", " ").replace(".", ",")

    def _currency_code(self):
        """Currency code for the summary - from the wallet, or the combo on create"""
        if self.wallet is not None:
            return self.wallet.currency.name
        data = self.currency_input.get_data()
        return Currency(data).name if data else ""

    # Suggestions
    def _create_hint_row(self, on_use):
        """Build a 'Last N months: X   Use' row that sits under an input."""
        widget = QWidget(self)
        layout = QHBoxLayout(widget)
        layout.setContentsMargins(0, 0, 0, 5)
        layout.setSpacing(8)

        label = QLabel(widget)
        label.setObjectName("inputSubLabel")

        button = PushButton(
            object_name="viewAllButton",
            width=34,
            height=18,
            on_click=on_use,
        )

        layout.addWidget(label)
        layout.addStretch(1)
        layout.addWidget(button)

        widget.hide()
        return widget, label, button

    def _init_suggestions(self):
        """A new wallet has no history, so there is nothing to suggest from."""
        if self.dialog_type == DialogType.CREATE:
            self.month_control.hide()
            self.income_hint.hide()
            self.expenses_hint.hide()
            return

        months_available = self.service.get_months_of_history(
            wallet_id=self.wallet.id,
        )

        usable = [
            window for window, _ in SUGGESTION_WINDOWS if window <= months_available
        ]
        self.month_control.set_enabled_values(usable)

        if not usable:
            self._no_history = True
            self.month_control.set_sub_text(self.tr("Not enough history to suggest from"))
            self.month_control.set_end_text("")
            return

        # Fall back to the widest window the wallet can actually cover.
        if self.month_control.get_data() not in usable:
            self.month_control.set_data(max(usable))

        self._refresh_suggestions()

    def _refresh_suggestions(self, months: int = None):
        """Recalculate both hints, and the scheduled outflow the summary needs."""
        if self.dialog_type == DialogType.CREATE or self.wallet is None:
            return

        if months is None:
            months = self.month_control.get_data()

        # Queried once per window change rather than per keystroke.
        self.recurring_outflow = self.service.get_recurring_outflow(
            wallet_id=self.wallet.id,
            months=months,
        )

        self.suggestion = self.service.get_plan_suggestion(
            wallet_id=self.wallet.id,
            months=months,
        )

        if self.suggestion is None:
            self.income_hint.hide()
            self.expenses_hint.hide()
            return

        self._update_hint_texts()

        self.income_hint.show()
        self.expenses_hint.show()

        self._update_summary()

    def _update_hint_texts(self):
        """Set the "Last N months: X" hint texts for the current suggestion."""
        if self.suggestion is None:
            return

        counted = self.suggestion.months_counted
        self.income_hint_label.setText(
            self.tr("Last %n month(s): {0}", "", counted).format(
                format_balance(self.suggestion.income)
            )
        )
        self.expenses_hint_label.setText(
            self.tr("Last %n month(s), everyday spending: {0}", "", counted).format(
                format_balance(self.suggestion.expenses)
            )
        )

    def _use_income_suggestion(self):
        """Copy the suggested income into the input"""
        if self.suggestion is None:
            return
        self.net_salary_edit.set_value(self._format_amount(self.suggestion.income))
        self._update_summary()

    def _use_expense_suggestion(self):
        """Copy the suggested everyday spending into the input"""
        if self.suggestion is None:
            return
        self.expenses_edit.set_value(self._format_amount(self.suggestion.expenses))
        self._update_summary()

    def _create_or_save(self):
        """Create or save wallet in database"""
        # Validation
        msg = []

        # Validate inputs
        required_fields = {
            self.tr("name"): self.name_input,
            self.tr("currency"): self.currency_input,
            self.tr("initial balance"): self.in_balance_input,
        }
        msg = [name for name, field in required_fields.items() if not field.is_filled()]

        # Display error box if sth must be filled
        if len(msg) > 0:
            self._show_error(self.tr("Please fill in: {0}").format(", ".join(msg)))
            return

        if self.dialog_type == DialogType.EDIT:
            self._update_wallet()
        else:
            self._create_wallet()

    def _create_wallet(self):
        """Create wallet method"""
        try:
            self.service.create_wallet(
                user_id=self.service.app_state.active_user_id,
                name=self.name_input.get_value(),
                currency=self.currency_input.get_data(),
                initial_balance=self.in_balance_input.get_value(),
                net_salary_monthly=self._plan_value(self.net_salary_edit),
                everyday_spending_monthly=self._plan_value(self.expenses_edit),
                forecast_floor=self._plan_value(self.floor_input),
            )
            self.close()
        except ValidationError as e:
            self._show_error(str(e))
        except AppError as e:
            self._show_error(self.tr("Something went wrong: {0}").format(e))

    def _update_wallet(self):
        """Update wallet method"""
        updated_wallet = replace(self.wallet)

        updated_wallet.name = self.name_input.get_value()
        updated_wallet.initial_balance = self.in_balance_input.get_value()
        updated_wallet.net_salary_monthly = self._plan_value(self.net_salary_edit)
        updated_wallet.everyday_spending_monthly = self._plan_value(self.expenses_edit)
        updated_wallet.forecast_floor = self._plan_value(self.floor_input)

        try:
            self.service.update_wallet(wallet=updated_wallet)
            self.close()
        except ValidationError as e:
            self._show_error(str(e))
        except AppError as e:
            self._show_error(self.tr("Something went wrong: {0}").format(e))

    @staticmethod
    def _plan_value(field):
        """Empty plan field means 'not set' (NULL), not zero."""
        if not field.is_filled():
            return None
        return field.get_value()

    def _show_error(self, msg: str):
        """Show error dialog"""
        show_error(self, message=msg)

    def _update_summary(self):
        """Updates summary widget - live recompute"""

        net = self._plan_value(self.net_salary_edit)
        everyday = self._plan_value(self.expenses_edit)

        self.wallet_summary = self.service.calculate_summary(
            net=net,
            everyday=everyday,
            recurring_outflow=self.recurring_outflow,
        )

        sign = "+" if self.wallet_summary.left_each_month >= 0 else MINUS_SIGN
        self.left_amount.setText(
            f"{sign}{format_balance(abs(self.wallet_summary.left_each_month))} "
            f"{self._currency_code()}"
        )

        self.savings_rate_amount.setText(
            f"{self.wallet_summary.savings_rate * 100:.1f}%".replace(".", ",")
            if self.wallet_summary.savings_rate is not None
            else "—"
        )

        positive = "true" if self.wallet_summary.left_each_month >= 0 else "false"
        for label in (self.left_amount, self.savings_rate_amount):
            label.setProperty("positive", positive)
            label.style().unpolish(label)
            label.style().polish(label)
