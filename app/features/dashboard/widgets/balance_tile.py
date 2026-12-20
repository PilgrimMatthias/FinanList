from PySide6.QtCore import Qt
from PySide6.QtWidgets import QVBoxLayout, QHBoxLayout, QLabel, QFrame
from app.core.enums import Currency
from app.core.utils import format_balance, set_tabular
from app.core.localization import Retranslatable


class BalanceTile(Retranslatable, QFrame):
    """
    Balnce Tile presents current wallet balance displayed as a card.
    """
    def __init__(self, balance:float = 0, currency:Currency = Currency.PLN, wallet_name:str = "Wallet", parent=None):
        super().__init__(parent=parent)
        self.balance = balance
        self.currency = currency
        self.wallet_name = wallet_name

        self.setObjectName("balanceTile")

        self.top_title = QLabel(self)
        self.top_title.setObjectName("balanceTileLabel")

        self.balance_label = QLabel(self)
        self.balance_label.setText(format_balance(self.balance))
        self.balance_label.setObjectName("balanceTileAmount")
        set_tabular(self.balance_label)

        # Currency code after the number, smaller and muted
        self.currency_label = QLabel(self)
        self.currency_label.setText(self.currency.name)
        self.currency_label.setObjectName("balanceTileCurrency")

        amount_row = QHBoxLayout()
        amount_row.setSpacing(6)
        amount_row.setContentsMargins(0, 0, 0, 0)
        amount_row.addWidget(self.balance_label, alignment=Qt.AlignmentFlag.AlignBaseline)
        amount_row.addWidget(self.currency_label, alignment=Qt.AlignmentFlag.AlignBaseline)
        amount_row.addStretch()

        self.wallet_name_label = QLabel(self)
        self.wallet_name_label.setText(self.wallet_name)
        self.wallet_name_label.setObjectName("balanceTileWallet")

        # Main layout
        main_layout = QVBoxLayout(self)
        main_layout.setSpacing(8)
        main_layout.setContentsMargins(20, 20, 20, 20)

        # Add widgets
        main_layout.addWidget(self.top_title)
        main_layout.addLayout(amount_row)
        main_layout.addWidget(self.wallet_name_label)
        main_layout.addStretch()

        self.retranslate_ui()

    def retranslate_ui(self) -> None:
        """Set the static texts in the active language."""
        self.top_title.setText(self.tr("ACCOUNT BALANCE"))


    def set_data(self, balance:float = None, currency:Currency = None, wallet_name:str = None):
        """Set's data for widget"""
        if balance is not None:
            self.balance = balance

        if currency is not None:
            self.currency = currency

        if balance is not None or currency is not None:
            self._update_balance()

        if wallet_name is not None:
            self.wallet_name = wallet_name
            self._update_wallet()

    # Helpers
    def _update_balance(self):
        """Updates balance label"""
        self.balance_label.setText(format_balance(self.balance))
        self.currency_label.setText(self.currency.name)

    def _update_wallet(self):
        "Updates wallet name label"
        self.wallet_name_label.setText(self.wallet_name)





