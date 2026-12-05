from datetime import datetime, date
from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

from app.core import AppState
from app.core.enums import OperationType
from app.core.exceptions import ValidationError
from app.core.utils import is_number, is_date, as_float
from app.core.constants import (
    IMPORT_TEMPLATE_COLUMNS,
    IMPORT_TEMPLATE_HINTS,
    IMPORT_CATEGORIES_COLUMNS,
    IMPORT_DATE_FORMATS,
)
from app.database import Wallet, Transaction
from app.database.repositories import WalletRepo, CategoryRepo, TransactionRepo

from .models import ImportRow, RowIssue

TRANSACTIONS_SHEET = "Transactions"
CATEGORIES_SHEET = "Categories"
LISTS_SHEET = "Lists"

# Column indexes in ImportRow / table order
TITLE_COL = 0
DESCRIPTION_COL = 1
DATE_COL = 2
OPERATION_COL = 3
MAIN_COL = 4
SUB_COL = 5
MERCHANT_COL = 6
AMOUNT_COL = 7

HEADER_FILL = PatternFill("solid", fgColor="E6EEFA")


class ImporterService:
    def __init__(
        self,
        wallet_repo: WalletRepo,
        category_repo: CategoryRepo,
        transaction_repo: TransactionRepo,
        app_state: AppState,
    ):
        self.wallet_repo = wallet_repo
        self.category_repo = category_repo
        self.transaction_repo = transaction_repo
        self.app_state = app_state

    # data
    def get_active_wallet(self) -> Wallet | None:
        """Method to get active wallet"""
        return self.wallet_repo.get_by_id(self.app_state.active_wallet_id)

    def get_category_tree(self) -> dict[str, dict[str, int]]:
        """
        Main categories with their sub categories for active wallet.
        Protected categories (e.g. Uncategorized) are skipped like in transaction view.

        Returns:
            dict[str, dict[str, int]]: {main name: {sub name: sub category id}}.
        """
        tree: dict[str, dict[str, int]] = {}
        wallet_id = self.app_state.active_wallet_id
        if wallet_id is None:
            return tree

        for main in self.category_repo.get_main_categories(wallet_id=wallet_id):
            if main.is_protected:
                continue
            tree[main.name] = {
                sub.name: sub.id
                for sub in self.category_repo.get_subcategories(parent_id=main.id)
                if not sub.is_protected
            }

        return tree

    # validation
    def validate_rows(
        self, rows: list[ImportRow], tree: dict[str, dict[str, int]] | None = None
    ) -> list[RowIssue]:
        """
        Check every non blank row and return list of problems.

        Args:
            rows (list[ImportRow]): rows from importer.
            tree (dict, optional): category tree. Loaded from database when omitted.

        Returns:
            list[RowIssue]: problems sorted by row and column.
        """
        if tree is None:
            tree = self.get_category_tree()

        issues: list[RowIssue] = []
        for index, row in enumerate(rows):
            if row.is_blank():
                continue
            issues.extend(self._validate_row(index, row, tree))

        return issues

    def _validate_row(
        self, index: int, row: ImportRow, tree: dict[str, dict[str, int]]
    ) -> list[RowIssue]:
        """
        Validate single row.

        Args:
            index (int): row index.
            row (ImportRow): row.
            tree (dict): category tree.

        Returns:
            list[RowIssue]: problems in row.
        """
        issues = []

        def add(column: int, message: str):
            issues.append(RowIssue(row=index, column=column, message=message))

        # Title
        if not row.title.strip():
            add(TITLE_COL, "Title is required.")

        # Date
        date_value = row.date.strip()
        if not date_value:
            add(DATE_COL, "Date is required.")
        elif self.parse_date(date_value) is None:
            add(
                DATE_COL,
                f"“{date_value}” is not a valid date. Use YYYY-MM-DD or DD.MM.YYYY.",
            )

        # Operation type
        op_value = row.operation_type.strip()
        op_names = [op.value for op in OperationType]
        if not op_value:
            add(OPERATION_COL, "Operation type is required.")
        elif op_value not in op_names:
            suggestion = next(
                (name for name in op_names if name.lower() == op_value.lower()), None
            )
            message = f"“{op_value}” is not an operation type. Use {', '.join(op_names)}."
            if suggestion:
                message = f"“{op_value}” is not an operation type. Did you mean {suggestion}?"
            add(OPERATION_COL, message)

        # Categories
        main_value = row.main_category.strip()
        sub_value = row.sub_category.strip()
        if not main_value:
            add(MAIN_COL, "Main category is required.")
        elif main_value not in tree:
            add(MAIN_COL, self._missing_message(main_value, list(tree), "main category"))

        if not sub_value:
            add(SUB_COL, "Sub category is required.")
        elif main_value in tree and sub_value not in tree[main_value]:
            add(
                SUB_COL,
                self._missing_message(
                    sub_value, list(tree[main_value]), f"sub category of {main_value}"
                ),
            )

        # Amount
        amount_value = row.amount.strip()
        if not amount_value:
            add(AMOUNT_COL, "Amount is required.")
        else:
            amount = self.parse_amount(amount_value)
            if amount is None:
                add(AMOUNT_COL, f"“{amount_value}” is not a number. Use comma as decimal separator, e.g. 45,90.")
            elif amount <= 0:
                add(AMOUNT_COL, "Amount must be positive.")

        return issues

    # import
    def import_rows(self, rows: list[ImportRow]) -> int:
        """
        Validate rows and add them to active wallet as transactions in one database transaction.

        Args:
            rows (list[ImportRow]): rows from importer.

        Raises:
            ValidationError: if any row is invalid.

        Returns:
            int: number of created transactions.
        """
        wallet_id = self.app_state.active_wallet_id
        if wallet_id is None:
            raise ValidationError("No active wallet")

        tree = self.get_category_tree()
        if self.validate_rows(rows, tree):
            raise ValidationError("Some rows are invalid")

        transactions = [
            Transaction(
                wallet_id=wallet_id,
                category_id=tree[row.main_category.strip()][row.sub_category.strip()],
                title=row.title.strip(),
                description=row.description.strip() or None,
                date=self.parse_date(row.date.strip()),
                operation_type=OperationType(row.operation_type.strip()),
                merchant=row.merchant.strip() or None,
                amount=self.parse_amount(row.amount.strip()),
            )
            for row in rows
            if not row.is_blank()
        ]

        if not transactions:
            return 0

        with self.transaction_repo.db.transaction():
            for transaction in transactions:
                self.transaction_repo.create_no_commit(transaction)

        self.app_state.emit_transaction_change()

        return len(transactions)

    # files
    def read_file(self, path: str | Path) -> list[ImportRow]:
        """
        Load rows from filled template (xlsx) or csv. Columns are matched by header name.
        Values are not validated - user fixes them in importer.

        Args:
            path (str | Path): file path.

        Raises:
            ValidationError: when file can't be read or has no known columns.

        Returns:
            list[ImportRow]: loaded rows (blank rows dropped).
        """
        path = Path(path)
        try:
            if path.suffix.lower() == ".csv":
                df = pd.read_csv(path, sep=";", dtype=str, keep_default_na=False)
            else:
                sheets = pd.ExcelFile(path).sheet_names
                sheet = TRANSACTIONS_SHEET if TRANSACTIONS_SHEET in sheets else 0
                df = pd.read_excel(path, sheet_name=sheet, dtype=object, keep_default_na=False)
        except Exception as e:
            raise ValidationError(f"Could not read file: {e}")

        header_map = {str(col).strip().lower(): col for col in df.columns}
        columns = [header_map.get(name.lower()) for name in IMPORT_TEMPLATE_COLUMNS]
        if all(col is None for col in columns):
            raise ValidationError(
                "No importer columns found. Use the template from File › Download template."
            )

        rows = []
        for _, record in df.iterrows():
            values = [
                self._cell_to_text(record[col], index) if col is not None else ""
                for index, col in enumerate(columns)
            ]
            row = ImportRow.from_values(values)
            if row.is_blank() or self._is_hint_row(row):
                continue
            rows.append(row)

        return rows

    def export_rows(self, rows: list[ImportRow], path: str | Path):
        """
        Save rows in template layout so file can be loaded back.

        Args:
            rows (list[ImportRow]): rows from importer.
            path (str | Path): save path.
        """
        workbook = self._build_template([row for row in rows if not row.is_blank()])
        workbook.save(path)

    def save_template(self, path: str | Path):
        """
        Save blank, user fillable template with categories sheet.

        Args:
            path (str | Path): save path.
        """
        workbook = self._build_template([])
        workbook.save(path)

    def save_categories(self, path: str | Path):
        """
        Save available categories of active wallet.

        Args:
            path (str | Path): save path.
        """
        workbook = Workbook()
        sheet = workbook.active
        sheet.title = CATEGORIES_SHEET
        self._build_categories_sheet(sheet)
        workbook.save(path)

    # helpers
    @staticmethod
    def parse_date(value: str) -> str | None:
        """
        Parse date written as YYYY-MM-DD or DD.MM.YYYY.

        Args:
            value (str): date text.

        Returns:
            str | None: date as YYYY-MM-DD (database format) or None when invalid.
        """
        for date_format in IMPORT_DATE_FORMATS:
            if is_date(value, date_format):
                return datetime.strptime(value, date_format).strftime("%Y-%m-%d")
        return None

    @staticmethod
    def parse_amount(value: str) -> float | None:
        """
        Parse amount typed with comma (or dot) decimal separator and spaces.

        Args:
            value (str): amount text.

        Returns:
            float | None: amount or None when it is not a number.
        """
        cleaned = value.replace(" ", "").replace(" ", "")
        if not is_number(cleaned):
            return None
        amount = as_float(cleaned)
        if amount != amount or amount in (float("inf"), float("-inf")):
            return None
        return amount

    @staticmethod
    def _missing_message(value: str, options: list[str], kind: str) -> str:
        """
        Message for category not found, with case-insensitive suggestion.

        Args:
            value (str): typed value.
            options (list[str]): available names.
            kind (str): category kind used in message.

        Returns:
            str: message.
        """
        suggestion = next((o for o in options if o.lower() == value.lower()), None)
        if suggestion:
            return f"“{value}” is not an existing {kind}. Did you mean {suggestion}?"
        return f"“{value}” is not an existing {kind}."

    @staticmethod
    def _cell_to_text(value, column: int) -> str:
        """
        Convert value read from file to text used in importer.

        Args:
            value: cell value (str, number, datetime).
            column (int): column index.

        Returns:
            str: text value.
        """
        if value is None or (isinstance(value, float) and value != value):
            return ""
        if isinstance(value, (datetime, date, pd.Timestamp)):
            return value.strftime("%Y-%m-%d")
        if column == AMOUNT_COL and isinstance(value, (int, float)):
            return f"{value:.2f}".replace(".", ",")
        text = str(value).strip()
        if column == DATE_COL and len(text) == 19 and text.endswith("00:00:00"):
            text = text[:10]
        return text

    @staticmethod
    def _is_hint_row(row: ImportRow) -> bool:
        """True for template hint row (second row of template)"""
        return [v.lower() for v in row.values()] == [h.lower() for h in IMPORT_TEMPLATE_HINTS]

    def _build_template(self, rows: list[ImportRow]) -> Workbook:
        """
        Build workbook with Transactions, Categories and hidden Lists sheet.

        Args:
            rows (list[ImportRow]): rows to put below hint row.

        Returns:
            Workbook: workbook.
        """
        workbook = Workbook()

        # Transactions
        sheet = workbook.active
        sheet.title = TRANSACTIONS_SHEET
        sheet.append(IMPORT_TEMPLATE_COLUMNS)
        sheet.append(IMPORT_TEMPLATE_HINTS)
        for row in rows:
            sheet.append(row.values())

        for cell in sheet[1]:
            cell.font = Font(bold=True)
            cell.fill = HEADER_FILL
        for cell in sheet[2]:
            cell.font = Font(italic=True, color="808080")

        widths = [28, 30, 14, 16, 22, 22, 20, 14]
        for index, width in enumerate(widths):
            sheet.column_dimensions[chr(ord("A") + index)].width = width
        sheet.freeze_panes = "A3"

        # Hidden list with operation types for data validation
        lists = workbook.create_sheet(LISTS_SHEET)
        operation_types = [op.value for op in OperationType]
        for index, name in enumerate(operation_types, start=1):
            lists.cell(row=index, column=1, value=name)
        lists.sheet_state = "hidden"

        validation = DataValidation(
            type="list",
            formula1=f"={LISTS_SHEET}!$A$1:$A${len(operation_types)}",
            allow_blank=True,
        )
        sheet.add_data_validation(validation)
        validation.add("D3:D1048576")

        # Categories
        categories = workbook.create_sheet(CATEGORIES_SHEET, index=1)
        self._build_categories_sheet(categories)

        workbook.active = 0
        return workbook

    def _build_categories_sheet(self, sheet):
        """
        Fill sheet with operation type, main and sub category of active wallet.

        Args:
            sheet (Worksheet): sheet to fill.
        """
        sheet.append(IMPORT_CATEGORIES_COLUMNS)
        for cell in sheet[1]:
            cell.font = Font(bold=True)
            cell.fill = HEADER_FILL

        wallet_id = self.app_state.active_wallet_id
        if wallet_id is not None:
            for main in self.category_repo.get_main_categories(wallet_id=wallet_id):
                if main.is_protected:
                    continue
                for sub in self.category_repo.get_subcategories(parent_id=main.id):
                    if sub.is_protected:
                        continue
                    operation = sub.operation_type.value if sub.operation_type else ""
                    sheet.append([operation, main.name, sub.name])

        for column, width in zip("ABC", (18, 24, 24)):
            sheet.column_dimensions[column].width = width
