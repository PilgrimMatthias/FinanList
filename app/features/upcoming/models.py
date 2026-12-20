from app.database.models import RecurringTransaction, Transaction
from dataclasses import dataclass, field
from app.core.enums import Currency
from datetime import date
from .enums import OccurenceAction


@dataclass
class OccurenceDesision:
    """
    Represents occurence transactions decision.
    """
    recurring_id:int
    scheduled_date:date
    transaction: Transaction | None
    action: OccurenceAction = OccurenceAction.ACCEPT

    @property
    def amount(self) -> float:
        return self.transaction.amount

    @property
    def date(self) -> float:
        return self.transaction.date

    def to_transaction(self) -> Transaction:
        """The transaction as it should be saved."""
        return replace(self.transaction, amount=self.amount)

@dataclass
class RecurringTransactionDisplay:
    """
    Represents recurring ransaction used for display in upcomings table.
    Beside basic recurring transaction model this class has also information abaout categories names and colors and also if it is overdue and days until due.
    """

    recurring: RecurringTransaction
    main_category_name: str
    main_category_color: str
    sub_category_name: str
    sub_category_color: str
    days_until_due: int  # negative if overdue
    currency: Currency
    occurrences: list[OccurenceDesision] = field(default_factory=list)

    @property
    def is_overdue(self) -> bool:
        return self.days_until_due < 0
