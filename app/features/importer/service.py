from PySide6.QtCore import QCoreApplication
from datetime import datetime, date
from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

from app.core import AppState
from app.core.exceptions import ValidationError
from app.core.utils import is_number, is_date, as_float
from app.core.constants import (
    IMPORT_CONTEXT,
    IMPORT_TEMPLATE_COLUMNS,
    IMPORT_TEMPLATE_HINTS,
    IMPORT_CATEGORIES_COLUMNS,
    IMPORT_DATE_FORMATS,
    IMPORT_TRANSACTIONS_SHEET,
    IMPORT_CATEGORIES_SHEET,
    IMPORT_LISTS_SHEET,
    file_text,
)
from app.core.localization import (
    match_source,
    operation_type_label,
    operation_type_labels,
    parse_operation_type,
)
from app.database import Wallet, Transaction
from app.database.repositories import WalletRepo, CategoryRepo, TransactionRepo

from .models import ImportRow, RowIssue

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
            add(TITLE_COL, QCoreApplication.translate("ImporterService", "Title is required."))

        # Date
        date_value = row.date.strip()
        if not date_value:
            add(DATE_COL, QCoreApplication.translate("ImporterService", "Date is required."))
        elif self.parse_date(date_value) is None:
            add(
                DATE_COL,
                QCoreApplication.translate("ImporterService", 
                    "“{0}” is not a valid date. Use YYYY-MM-DD or DD.MM.YYYY."
                ).format(date_value),
            )

        # Operation type
        # accepted in any supported language, case-insensitive
        op_value = row.operation_type.strip()
        if not op_value:
            add(OPERATION_COL, QCoreApplication.translate("ImporterService", "Operation type is required."))
        elif parse_operation_type(op_value) is None:
            add(
                OPERATION_COL,
                QCoreApplication.translate(
                    "ImporterService", "“{0}” is not an operation type. Use {1}."
                ).format(op_value, ", ".join(operation_type_labels())),
            )

        # Categories
        main_value = row.main_category.strip()
        sub_value = row.sub_category.strip()
        if not main_value:
            add(MAIN_COL, QCoreApplication.translate("ImporterService", "Main category is required."))
        elif main_value not in tree:
            add(
                MAIN_COL,
                self._missing_message(
                    main_value,
                    list(tree),
                    QCoreApplication.translate("ImporterService", "“{0}” is not an existing main category."),
                    QCoreApplication.translate("ImporterService", 
                        "“{0}” is not an existing main category. Did you mean {1}?"
                    ),
                ),
            )

        if not sub_value:
            add(SUB_COL, QCoreApplication.translate("ImporterService", "Sub category is required."))
        elif main_value in tree and sub_value not in tree[main_value]:
            add(
                SUB_COL,
                self._missing_message(
                    sub_value,
                    list(tree[main_value]),
                    QCoreApplication.translate("ImporterService", 
                        "“{0}” is not an existing sub category of {2}."
                    ),
                    QCoreApplication.translate("ImporterService", 
                        "“{0}” is not an existing sub category of {2}. Did you mean {1}?"
                    ),
                    main_value,
                ),
            )

        # Amount
        amount_value = row.amount.strip()
        if not amount_value:
            add(AMOUNT_COL, QCoreApplication.translate("ImporterService", "Amount is required."))
        else:
            amount = self.parse_amount(amount_value)
            if amount is None:
                add(
                    AMOUNT_COL,
                    QCoreApplication.translate("ImporterService", 
                        "“{0}” is not a number. Use comma as decimal separator, e.g. 45,90."
                    ).format(amount_value),
                )
            elif amount <= 0:
                add(AMOUNT_COL, QCoreApplication.translate("ImporterService", "Amount must be positive."))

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
            raise ValidationError(QCoreApplication.translate("ImporterService", "No active wallet"))

        tree = self.get_category_tree()
        if self.validate_rows(rows, tree):
            raise ValidationError(QCoreApplication.translate("ImporterService", "Some rows are invalid"))

        transactions = [
            Transaction(
                wallet_id=wallet_id,
                category_id=tree[row.main_category.strip()][row.sub_category.strip()],
                title=row.title.strip(),
                description=row.description.strip() or None,
                date=self.parse_date(row.date.strip()),
                operation_type=parse_operation_type(row.operation_type),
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
                # Transactions sheet named in any language, else the first one
                sheet = next(
                    (
                        name
                        for name in sheets
                        if match_source(name, IMPORT_CONTEXT, [IMPORT_TRANSACTIONS_SHEET])
                    ),
                    0,
                )
                df = pd.read_excel(path, sheet_name=sheet, dtype=object, keep_default_na=False)
        except Exception as e:
            raise ValidationError(
                QCoreApplication.translate("ImporterService", "Could not read file: {0}").format(e)
            )

        # Headers may be written in any supported language
        header_map = {}
        for col in df.columns:
            source = match_source(str(col), IMPORT_CONTEXT, IMPORT_TEMPLATE_COLUMNS)
            if source is not None and source not in header_map:
                header_map[source] = col
        columns = [header_map.get(name) for name in IMPORT_TEMPLATE_COLUMNS]
        if all(col is None for col in columns):
            raise ValidationError(
                QCoreApplication.translate("ImporterService", "No importer columns found. Use the template from File › Download template.")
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
        rows = [self._with_active_operation_label(row) for row in rows if not row.is_blank()]
        workbook = self._build_template(rows)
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
        sheet.title = file_text(IMPORT_CATEGORIES_SHEET)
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
    def _missing_message(
        value: str,
        options: list[str],
        not_found: str,
        with_suggestion: str,
        parent: str = "",
    ) -> str:
        """
        Message for category not found, with case-insensitive suggestion.

        Args:
            value (str): typed value.
            options (list[str]): available names.
            not_found (str): translated template; {0} value, {2} parent.
            with_suggestion (str): translated template; {0} value, {1} suggestion, {2} parent.
            parent (str, optional): main category name for sub category messages.

        Returns:
            str: message.
        """
        suggestion = next((o for o in options if o.lower() == value.lower()), None)
        if suggestion:
            return with_suggestion.format(value, suggestion, parent)
        return not_found.format(value, "", parent)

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
        """True for template hint row (second row of template), in any supported language"""
        values = row.values()
        return len(values) == len(IMPORT_TEMPLATE_HINTS) and all(
            match_source(value, IMPORT_CONTEXT, [hint]) is not None
            for value, hint in zip(values, IMPORT_TEMPLATE_HINTS)
        )

    @staticmethod
    def _with_active_operation_label(row: ImportRow) -> ImportRow:
        """
        Copy of row with a recognised operation type written in the active language.

        Args:
            row (ImportRow): row from importer.

        Returns:
            ImportRow: row to write; unknown operation text is kept as typed.
        """
        operation = parse_operation_type(row.operation_type)
        if operation is None:
            return row
        values = row.values()
        values[OPERATION_COL] = operation_type_label(operation)
        return ImportRow.from_values(values)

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
        sheet.title = file_text(IMPORT_TRANSACTIONS_SHEET)
        sheet.append([file_text(name) for name in IMPORT_TEMPLATE_COLUMNS])
        sheet.append([file_text(hint) for hint in IMPORT_TEMPLATE_HINTS])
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
        lists_name = file_text(IMPORT_LISTS_SHEET)
        lists = workbook.create_sheet(lists_name)
        operation_types = operation_type_labels()
        for index, name in enumerate(operation_types, start=1):
            lists.cell(row=index, column=1, value=name)
        lists.sheet_state = "hidden"

        validation = DataValidation(
            type="list",
            formula1=f"='{lists_name}'!$A$1:$A${len(operation_types)}",
            allow_blank=True,
        )
        sheet.add_data_validation(validation)
        validation.add("D3:D1048576")

        # Categories
        categories = workbook.create_sheet(file_text(IMPORT_CATEGORIES_SHEET), index=1)
        self._build_categories_sheet(categories)

        workbook.active = 0
        return workbook

    def _build_categories_sheet(self, sheet):
        """
        Fill sheet with operation type, main and sub category of active wallet.

        Args:
            sheet (Worksheet): sheet to fill.
        """
        sheet.append([file_text(name) for name in IMPORT_CATEGORIES_COLUMNS])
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
                    operation = operation_type_label(sub.operation_type)
                    sheet.append([operation, main.name, sub.name])

        for column, width in zip("ABC", (18, 24, 24)):
            sheet.column_dimensions[column].width = width
