DEFAULT_MAIN_CATEGORIES = ["Home", "Private"]

DEFAULT_SUB_CATEGORIES = ["Food", "Media", "Fees"]

TRANSACTIONS_EXPORT_COLUMNS = [
    "Title",
    "Wallet name",
    "Main category",
    "Sub category",
    "Description",
    "Date",
    "Operation type",
    "Merchant/Payee",
    "Amount",
    "Currency",
]


DEF_TRANSACTION_EXPORT_FILE_NAME = "Transactions_Export_{date}.xlsx"

# Importer
IMPORT_TEMPLATE_COLUMNS = [
    "Title",
    "Description",
    "Date",
    "Operation type",
    "Main category",
    "Sub category",
    "Merchant",
    "Amount",
]

IMPORT_TEMPLATE_HINTS = [
    "required",
    "optional",
    "YYYY-MM-DD",
    "dropdown",
    "from Categories",
    "from Categories",
    "optional",
    "> 0, comma decimal",
]

IMPORT_CATEGORIES_COLUMNS = ["Operation type", "Main category", "Sub category"]

IMPORT_DATE_FORMATS = ["%Y-%m-%d", "%d.%m.%Y"]

DEF_IMPORT_TEMPLATE_FILE_NAME = "FinanList_import_template.xlsx"
DEF_IMPORT_EXPORT_FILE_NAME = "FinanList_import_{date}.xlsx"
DEF_CATEGORIES_FILE_NAME = "FinanList_categories_{date}.xlsx"
