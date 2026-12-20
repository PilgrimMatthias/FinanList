from PySide6.QtWidgets import QVBoxLayout, QHBoxLayout, QLabel, QFrame, QWidget
from ..models import MonthSummary
from app.core.widgets.line_frames import HLine
from app.core.utils import format_balance, format_signed, set_tabular, MINUS_SIGN
from app.core.localization import Retranslatable



class MonthTile(Retranslatable, QFrame):
    """
    Month tile presents current month income and outgoing amount with net calculation.

    """
    def __init__(self, current_month:str = "", month_summary: MonthSummary = None, parent = None):
        super().__init__(parent)
        self.month_summary = month_summary or MonthSummary()
        self.current_month = current_month

        self.setObjectName("monthTile")    

        self.month_label = QLabel(self)
        self.month_label.setObjectName("monthTileTopLabel")

        # Income widget
        income_widget = QWidget(self)
        income_layout = QHBoxLayout(income_widget)
        income_layout.setSpacing(0)
        income_layout.setContentsMargins(0,0,0,0)

        self.income_label = income_label = QLabel(self)
        income_label.setObjectName("monthTileMiddleLabel")

        self.income_amount_label = QLabel(self)
        self.income_amount_label.setText(f"+{format_balance(self.month_summary.income)}")
        self.income_amount_label.setObjectName("monthTileIncome")

        income_layout.addWidget(income_label)
        income_layout.addStretch()
        income_layout.addWidget(self.income_amount_label)

        # Expenses widget
        expenses_widget = QWidget(self)
        expenses_layout = QHBoxLayout(expenses_widget)
        expenses_layout.setSpacing(0)
        expenses_layout.setContentsMargins(0,0,0,0)

        self.expenses_label = expenses_label = QLabel(self)
        expenses_label.setObjectName("monthTileMiddleLabel")

        self.expenses_amount_label = QLabel(self)
        self.expenses_amount_label.setText(f"{MINUS_SIGN}{format_balance(self.month_summary.outgoing)}")
        self.expenses_amount_label.setObjectName("monthTileExpense")

        expenses_layout.addWidget(expenses_label)
        expenses_layout.addStretch()
        expenses_layout.addWidget(self.expenses_amount_label)

        # Net widget
        net_widget = QWidget(self)
        net_layout = QHBoxLayout(net_widget)
        net_layout.setSpacing(0)
        net_layout.setContentsMargins(0,0,0,0)

        self.net_label = net_label = QLabel(self)
        net_label.setObjectName("monthTileBottomLabel")

        self.net_amount_label = QLabel(self)
        self.net_amount_label.setText(format_signed(self.month_summary.net))
        self.net_amount_label.setProperty("positive", self._net_state())
        self.net_amount_label.style().unpolish(self.net_amount_label)
        self.net_amount_label.style().polish(self.net_amount_label)
        self.net_amount_label.setObjectName("monthTileNet")
        for label in (self.income_amount_label, self.expenses_amount_label, self.net_amount_label):
            set_tabular(label)

        net_layout.addWidget(net_label)
        net_layout.addStretch()
        net_layout.addWidget(self.net_amount_label)

        h_line = HLine()

        # Main layout
        main_layout = QVBoxLayout(self)
        main_layout.setSpacing(5)
        main_layout.setContentsMargins(20, 20, 20, 20)

        # Add widgets
        main_layout.addWidget(self.month_label)
        main_layout.addWidget(income_widget)
        main_layout.addWidget(expenses_widget)
        main_layout.addWidget(h_line)
        main_layout.addWidget(net_widget)
        main_layout.addStretch()

        self.retranslate_ui()

    def retranslate_ui(self) -> None:
        """Set every text in the active language."""
        self.income_label.setText(self.tr("Income"))
        self.expenses_label.setText(self.tr("Outgoing"))
        self.net_label.setText(self.tr("Net"))
        self._update_month_label()

    def _update_month_label(self) -> None:
        """Set the "<MONTH> SO FAR" caption."""
        self.month_label.setText(self.tr("{0} SO FAR").format(self.current_month.upper()))

    def set_data(self, current_month:str = None, month_summary: MonthSummary = None):
        """Set's data in ui"""
        if current_month is not None:
            self.current_month = current_month
            self._update_month_label()

        if month_summary is not None:
            self.month_summary = month_summary
            self.income_amount_label.setText(f"+{format_balance(self.month_summary.income)}")
            self.expenses_amount_label.setText(f"{MINUS_SIGN}{format_balance(self.month_summary.outgoing)}")

            self.net_amount_label.setText(format_signed(self.month_summary.net))
            self.net_amount_label.setProperty("positive", self._net_state())
            self.net_amount_label.style().unpolish(self.net_amount_label)
            self.net_amount_label.style().polish(self.net_amount_label)

    def _net_state(self) -> str:
        """QSS state for the net amount: zero stays ink (no colour, no sign)."""
        net = round(self.month_summary.net, 2)
        if net == 0:
            return "zero"
        return "true" if net > 0 else "false"
