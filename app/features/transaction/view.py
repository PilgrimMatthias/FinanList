from dataclasses import replace
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QWidget,
    QLabel,
    QVBoxLayout,
    QHBoxLayout,
    QSizePolicy,
    QFrame,
    QScrollArea,
    QDialog,
)

from app.core import (
    Frame,
    TextInput,
    PushButton,
    ComboBox,
    DateInput,
    HLine,
    DialogFooter,
    MINUS_SIGN,
    show_error,
    cast_datetime_to_str,
    show_confirmation
)

from app.core.enums import OperationType, RecurrenceInterval
from app.core.localization import Retranslatable, operation_type_label, recurrence_label
from .service import TransactionService
from app.config import (
    TRANSACTION_WINDOW_WIDTH,
    TRANSACTION_WINDOW_HEIGHT,
)
from app.core.exceptions import ValidationError, AppError
from app.database.models import Transaction, RecurringTransaction
from enum import StrEnum

from app.core.utils import cast_str_to_datetime


class CREATION_TYPE(StrEnum):
    CREATE = "create"
    EDIT_RECURRING = "edit-recurring"
    EDIT_ONE_TIME = "edit_one_time"


class TransactionView(Retranslatable, QDialog):
    def __init__(
        self,
        service: TransactionService,
        transaction: Transaction | RecurringTransaction = None,
        parent=None,
    ):
        super().__init__(parent)

        self.service = service
        self.transaction = transaction

        self.main_categories = self.service.get_all_main_categories(
            wallet_id=self.service.get_active_wallet().id
        )

        self.sub_categories = self.service.get_all_sub_categories(
            self.main_categories[0].name
        )

        if transaction is None:
            self._mode = CREATION_TYPE.CREATE
        elif isinstance(transaction, RecurringTransaction):
            self._mode = CREATION_TYPE.EDIT_RECURRING
        else:
            self._mode = CREATION_TYPE.EDIT_ONE_TIME

        self._init_view()

    def _init_view(self):
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        self.setFixedWidth(TRANSACTION_WINDOW_WIDTH)
        self.setFixedHeight(TRANSACTION_WINDOW_HEIGHT)

        # Scroll Area dla widżetu
        self.scroll_area = QScrollArea(self)
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setFrameShape(QFrame.NoFrame)

        # Główny layout contentu
        self.content = QWidget()
        self.content.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        self.content_layout = QVBoxLayout(self.content)
        self.content_layout.setContentsMargins(24, 24, 24, 8)
        self.content_layout.setSpacing(16)

        self.scroll_area.setWidget(self.content)

        # Title
        self.title_label = QLabel(self)
        self.title_label.setObjectName("transactionLabel")
        self.title_label.setAlignment(Qt.AlignmentFlag.AlignLeft)

        # Logo
        inputs_frame = Frame(self, add_stylesheet=False)
        input_layout = QVBoxLayout(inputs_frame)
        input_layout.setSpacing(4)
        input_layout.setContentsMargins(0, 0, 0, 0)

        # Transaction name input
        self.name_input = TextInput(
            parent=self,
            default_text=self._set_title(),
        )

        # Description input
        self.description_input = TextInput(
            parent=self,
            is_multiline=True,
            default_text=self._set_description(),
        )

        # Payee input
        self.payee_input = TextInput(
            parent=self,
            default_text=self._set_payee(),
        )

        wallet_type_frame = Frame(self, add_stylesheet=False)
        wallet_type_layout = QHBoxLayout(wallet_type_frame)
        wallet_type_layout.setContentsMargins(0, 0, 0, 0)
        wallet_type_layout.setSpacing(16)

        self.wallet_input = ComboBox(
            parent=self,
            values=[
                (wallet.id, wallet.name) for wallet in self.service.get_all_wallets()
            ],
            default_value=self._set_wallet(),
            on_change=self._on_wallet_change,
        )

        self.operation_type_input = ComboBox(
            parent=self,
            values=[(type.value, operation_type_label(type)) for type in OperationType],
            default_data=self._set_operation_type(),
        )

        wallet_type_layout.addWidget(self.wallet_input)
        wallet_type_layout.addWidget(self.operation_type_input)

        category_frame = Frame(self, add_stylesheet=False)
        category_layout = QHBoxLayout(category_frame)
        category_layout.setContentsMargins(0, 0, 0, 0)
        category_layout.setSpacing(16)

        self.main_category_input = ComboBox(
            parent=self,
            values=[(category.id, category.name) for category in self.main_categories],
            default_value=self._set_main_category(),
            on_change=self._on_main_category_change,
        )

        self.sub_category_input = ComboBox(
            parent=self,
            values=[(category.id, category.name) for category in self.sub_categories],
            default_value=self._set_sub_category(),
        )

        category_layout.addWidget(self.main_category_input)
        category_layout.addWidget(self.sub_category_input)

        # Amount input
        self.amount_input = TextInput(
            parent=self,
            placeholder="0,00",
            validate_number=True,
            default_text=self._set_amount(),
        )
        self.operation_type_input.combo_box.currentIndexChanged.connect(
            self._update_amount_sign
        )
        self._update_amount_sign()

        date_frame = Frame(self, add_stylesheet=False)
        date_layout = QHBoxLayout(date_frame)
        date_layout.setContentsMargins(0, 0, 0, 0)
        date_layout.setSpacing(10)

        self.start_date_input = DateInput(
            parent=self,
            on_date_change=self._on_start_date_change,
            default_date=self._set_date(),
        )

        self.transaction_repeat_input = ComboBox(
            parent=self,
            values=[(type.value, recurrence_label(type)) for type in RecurrenceInterval],
            default_data=self._set_interval(),
            on_change=self._on_repeat_change,
        )

        date_layout.addWidget(self.start_date_input)
        date_layout.addWidget(self.transaction_repeat_input)

        self.end_date_input = DateInput(
            parent=self,
            on_date_change=self._on_end_date_change,
            nullable=True,
            default_date=self._set_end_date(),
        )

        input_layout.addWidget(self.name_input)
        input_layout.addWidget(
            self.description_input, alignment=Qt.AlignmentFlag.AlignTop
        )
        input_layout.addWidget(self.payee_input)
        input_layout.addWidget(wallet_type_frame)
        input_layout.addWidget(category_frame)
        input_layout.addWidget(self.amount_input)
        input_layout.addWidget(date_frame)
        input_layout.addWidget(self.end_date_input)

        self.cancel_btn = PushButton(width=110, object_name="dangerButton", on_click=self.close)

        self.create_btn = PushButton(width=110)

        self.delete_btn = PushButton(
            width=110,
             object_name="dangerButton",
            on_click=self._delete_transaction
        )
        self.delete_btn.hide()

        self.content_layout.addWidget(self.title_label)
        self.content_layout.addWidget(inputs_frame)
        self.content_layout.addStretch()

        # Footer: full-width rule + right-aligned actions (primary last)
        self.footer = DialogFooter(self.delete_btn, self.cancel_btn, self.create_btn, parent=self)

        # Main layout
        main_layout = QVBoxLayout(self)
        self.setLayout(main_layout)
        main_layout.setSpacing(0)
        main_layout.setContentsMargins(0, 0, 0, 0)

        # Add widgets
        main_layout.addWidget(self.scroll_area)
        main_layout.addWidget(self.footer)


        match self._mode:
            case CREATION_TYPE.CREATE:
                self.create_btn.set_on_click(on_click=self._create_transaction)
            case CREATION_TYPE.EDIT_RECURRING:
                self.transaction_repeat_input.show()
                self.end_date_input.show()
                self.create_btn.set_on_click(
                    on_click=self._update_recurring_transaction
                )
                self.delete_btn.show()
            case CREATION_TYPE.EDIT_ONE_TIME:
                self.transaction_repeat_input.hide()
                self.end_date_input.hide()
                self.create_btn.set_on_click(on_click=self._update_transaction)
                self.delete_btn.show()

        self._on_repeat_change()

        self.retranslate_ui()

    def retranslate_ui(self) -> None:
        """Set every text of the form in the active language."""
        self.title_label.setText(
            self.tr("New transaction") if self.transaction is None else self.tr("Edit transaction")
        )
        self.name_input.set_label(self.tr("Name"))
        self.name_input.set_placeholder(self.tr("Enter transaction name"))
        self.description_input.set_label(self.tr("Description"))
        self.description_input.set_placeholder(self.tr("Enter description (optional)"))
        self.payee_input.set_label(self.tr("Payee"))
        self.payee_input.set_placeholder(self.tr("Enter payee"))
        self.wallet_input.set_label(self.tr("Wallet"))
        self.wallet_input.set_placeholder(self.tr("Choose wallet"))
        self.operation_type_input.set_label(self.tr("Type"))
        self.operation_type_input.set_placeholder(self.tr("Choose type"))
        self.operation_type_input.set_item_texts(
            [operation_type_label(type) for type in OperationType]
        )
        self.main_category_input.set_label(self.tr("Main category"))
        self.main_category_input.set_placeholder(self.tr("Choose category"))
        self.sub_category_input.set_label(self.tr("Subcategory"))
        self.sub_category_input.set_placeholder(self.tr("Choose category"))
        self.amount_input.set_label(self.tr("Amount"))
        self.start_date_input.set_label_text(
            self.tr("Date") if self._mode == CREATION_TYPE.EDIT_ONE_TIME else self.tr("Start date")
        )
        self.transaction_repeat_input.set_label(self.tr("Repetition"))
        self.transaction_repeat_input.set_placeholder(self.tr("Choose repeat interval"))
        self.transaction_repeat_input.set_item_texts(
            [recurrence_label(type) for type in RecurrenceInterval]
        )
        self.end_date_input.set_label_text(
            self.tr("End date (optional, leave empty for until cancelled)")
        )
        self.end_date_input.set_placeholder(self.tr("Select date"))

        self.cancel_btn.setText(self.tr("Cancel"))
        self.create_btn.setText(
            self.tr("Create") if self._mode == CREATION_TYPE.CREATE else self.tr("Save")
        )
        self.delete_btn.setText(self.tr("Delete"))

    def _update_amount_sign(self, *_):
        """Sign before the amount follows the type: + income, − everything else."""
        value = self.operation_type_input.get_data()
        try:
            operation = OperationType(value)
        except ValueError:
            self.amount_input.set_amount_style(None, None)
            return
        sign = "+" if operation == OperationType.INCOME else MINUS_SIGN
        self.amount_input.set_amount_style(sign, operation.name.lower())

    def _set_title(self) -> str:
        return self.transaction.title if self.transaction is not None else None

    def _set_description(self) -> str:
        return self.transaction.description if self.transaction is not None else None

    def _set_payee(self) -> str:
        return self.transaction.merchant if self.transaction is not None else None

    def _set_wallet(self) -> str:
        return (
            self.service.get_wallet_by_id(id=self.transaction.wallet_id).name
            if self.transaction is not None
            else self.service.get_active_wallet().name
        )

    def _set_operation_type(self) -> str:
        return (
            self.transaction.operation_type
            if self.transaction is not None
            else OperationType.EXPENSE.value
        )

    def _set_main_category(self) -> str:
        if self.transaction is not None:
            main_cat = self.service.get_main_category_by_id(
                sub_id=self.transaction.category_id
            )

            self.sub_categories = self.service.get_all_sub_categories(main_cat.name)

            return main_cat.name

        return self.main_categories[0].name

    def _set_sub_category(self) -> str:
        if self.transaction is not None:

            sub_cat = self.service.get_sub_category_by_id(
                id=self.transaction.category_id
            )

            return sub_cat.name

        return self.sub_categories[0].name

    def _set_amount(self):
        return (
            f"{self.transaction.amount:,.2f}".replace(",", " ").replace(".", ",")
            if self.transaction is not None
            else None
        )

    def _set_date(self):
        if self.transaction is None:
            return None
        if self._mode == CREATION_TYPE.EDIT_RECURRING:
            return self.transaction.start_date
        return self.transaction.date

    def _set_interval(self):
        if self._mode == CREATION_TYPE.EDIT_RECURRING:
            return self.transaction.recurrence_interval

        return RecurrenceInterval.DOES_NOT_REPEAT.value

    def _set_end_date(self):
        if self._mode == CREATION_TYPE.EDIT_RECURRING:
            return self.transaction.end_date

        return None

    def _on_repeat_change(self):
        """On repeat change trigger - show/hide end date box"""
        current_repeat = RecurrenceInterval(self.transaction_repeat_input.get_data())

        if current_repeat == RecurrenceInterval.DOES_NOT_REPEAT:
            self.end_date_input.setVisible(False)
        else:
            self.end_date_input.setVisible(True)

    def _on_main_category_change(self):
        """On main category change trigger - updates sub categories list"""
        current_category = self.main_category_input.get_value()

        wallet_id = self.wallet_input.get_data()
        wallet = self.service.get_wallet_by_id(wallet_id)

        self.sub_categories = self.service.get_all_sub_categories(
            name=current_category, wallet_id=wallet.id
        )

        self.sub_category_input.add_items_with_data(
            items=[(category.id, category.name) for category in self.sub_categories]
        )

    def _on_start_date_change(self):
        """On start data chnage trigger - sets start date to be higher or be todays date if any interval was choosen"""
        start_date = self.start_date_input.get_value()
        interval = RecurrenceInterval(self.transaction_repeat_input.get_data())

        proper_date = self.service.validate_start_date(
            start_date=start_date, interval=interval
        )

        if proper_date is not None:
            self.start_date_input.set_date(proper_date)

        self._on_end_date_change()

    def _on_end_date_change(self):
        """On end data chnage trigger - sets end date to be higher or equal start date"""
        start_date = self.start_date_input.get_value()
        end_date = self.end_date_input.get_value()

        if end_date is not None:

            proper_date = self.service.validate_end_date(
                start_date=start_date, end_date=end_date
            )

            if proper_date is not None:
                self.end_date_input.set_date(proper_date)

    def _on_wallet_change(self):
        """On wallet change trigger - updates list of categories"""
        wallet_id = self.wallet_input.get_data()
        wallet = self.service.get_wallet_by_id(wallet_id)

        self.main_categories = self.service.get_all_main_categories(wallet_id=wallet.id)

        self.sub_categories = self.service.get_all_sub_categories(
            name=self.main_categories[0].name, wallet_id=wallet.id
        )

        self.main_category_input.update_items(
            items=[category.name for category in self.main_categories]
        )
        self.sub_category_input.update_items(
            items=[category.name for category in self.sub_categories]
        )

    def _show_error(self, msg: str):
        """Show error dialog"""
        show_error(self, message=msg)

    def _validate_inputs(self) -> bool:
        msg = []

        # Validate inputs
        required_fields = {
            self.tr("name"): self.name_input,
            self.tr("date"): self.start_date_input,
            self.tr("wallet"): self.wallet_input,
            self.tr("operation type"): self.operation_type_input,
            self.tr("main category"): self.main_category_input,
            self.tr("sub category"): self.sub_category_input,
            self.tr("amount"): self.amount_input,
        }
        msg = [name for name, field in required_fields.items() if not field.is_filled()]

        # Display error box if sth must be filled
        if len(msg) > 0:
            self._show_error(self.tr("Please fill in: {0}").format(", ".join(msg)))
            return False

        return True

    def _create_transaction(self):
        """Create transaction and/or recurring transaction - based on user choices."""
        if not self._validate_inputs():
            return

        wallet_id = self.wallet_input.get_data()
        wallet = self.service.get_wallet_by_id(wallet_id)

        try:
            self.service.create_transaction(
                wallet=wallet,
                category_name=self.sub_category_input.get_value(),
                title=self.name_input.get_value(),
                start_date=self.start_date_input.get_value(),
                operation_type=OperationType(self.operation_type_input.get_data()),
                amount=self.amount_input.get_value(),
                description=self.description_input.get_value(),
                merchant=self.payee_input.get_value(),
                repeat_interval=RecurrenceInterval(
                    self.transaction_repeat_input.get_data()
                ),
                end_date=self.end_date_input.get_value(),
            )
            self.close()
        except ValidationError as e:
            self._show_error(str(e))
        except AppError as e:
            self._show_error(self.tr("Something went wrong: {0}").format(e))

    def _update_transaction(self):
        if not self._validate_inputs():
            return

        updated_transaction = replace(self.transaction)

        updated_transaction.title = self.name_input.get_value()
        updated_transaction.description = self.description_input.get_value()
        updated_transaction.merchant = self.payee_input.get_value()
        updated_transaction.wallet_id = self.wallet_input.get_data()
        updated_transaction.operation_type = OperationType(
            self.operation_type_input.get_data()
        )
        updated_transaction.category_id = self.sub_category_input.get_data()
        updated_transaction.amount = self.amount_input.get_value()
        updated_transaction.date = self.start_date_input.get_value()

        try:
            self.service.update_transaction(transaction=updated_transaction)
            self.close()
        except ValidationError as e:
            self._show_error(str(e))
        except AppError as e:
            self._show_error(self.tr("Something went wrong: {0}").format(e))

    def _update_recurring_transaction(self):
        if not self._validate_inputs():
            return

        updated_transaction = replace(self.transaction)

        updated_transaction.title = self.name_input.get_value()
        updated_transaction.description = self.description_input.get_value()
        updated_transaction.merchant = self.payee_input.get_value()
        updated_transaction.wallet_id = self.wallet_input.get_data()
        updated_transaction.operation_type = OperationType(
            self.operation_type_input.get_data()
        )
        updated_transaction.category_id = self.sub_category_input.get_data()
        updated_transaction.amount = self.amount_input.get_value()
        updated_transaction.start_date = self.start_date_input.get_value()
        updated_transaction.end_date = self.end_date_input.get_value()
        updated_transaction.recurrence_interval = RecurrenceInterval(
            self.transaction_repeat_input.get_data()
        )

        start_date_changed = False
        if self.start_date_input.get_value() != cast_str_to_datetime(self.transaction.start_date).date():
            start_date_changed = True

        try:
            self.service.update_recurring_transaction(transaction=updated_transaction, start_date_changed = start_date_changed)
            self.close()
        except ValidationError as e:
            self._show_error(str(e))
        except AppError as e:
            self._show_error(self.tr("Something went wrong: {0}").format(e))

    def _delete_transaction(self):
        """Method for deleting selected transaction from database"""

        message = self.tr("Are you sure you want to delete transaction?") + "\n\n"
        if show_confirmation(
            self, message, title=self.tr("Delete transaction"), confirm_text=self.tr("Delete")
        ):
            try:
                match self._mode:
                    case CREATION_TYPE.EDIT_ONE_TIME:
                        self.service.delete_transaction(id=self.transaction.id)
                    case CREATION_TYPE.EDIT_RECURRING:
                        self.service.delete_recurring_transaction(id=self.transaction.id)
                self.close()
            except ValidationError as e:
                show_error(self, str(e))
