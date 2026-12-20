from PySide6.QtCore import QCoreApplication, QT_TRANSLATE_NOOP

# Default data created for a new user / wallet. Names are source (English)
# strings; they are stored in the language active at creation time (see
# default_name). "Uncategorized" is not here on purpose: it is looked up by
# name, so it always stays English in the database.
DEFAULT_MAIN_CATEGORIES = [
    QT_TRANSLATE_NOOP("DefaultData", "Home"),
    QT_TRANSLATE_NOOP("DefaultData", "Private"),
]

DEFAULT_SUB_CATEGORIES = [
    QT_TRANSLATE_NOOP("DefaultData", "Food"),
    QT_TRANSLATE_NOOP("DefaultData", "Media"),
    QT_TRANSLATE_NOOP("DefaultData", "Fees"),
]

DEFAULT_INCOME_CATEGORY = QT_TRANSLATE_NOOP("DefaultData", "Income")
DEFAULT_WALLET_NAME = QT_TRANSLATE_NOOP("DefaultData", "Private Wallet")


def default_name(source: str) -> str:
    """Return a default data name in the active language.

    Args:
        source (str): Source name from the DEFAULT_* constants.

    Returns:
        str: Name to store in the database.
    """
    return QCoreApplication.translate("DefaultData", source)

# Files (import template, exports). Texts are source (English) strings,
# written in the active language with file_text(). Files are read back in any
# supported language (see app.core.localization.match_source).
EXPORT_CONTEXT = "ExportFile"
IMPORT_CONTEXT = "ImportFile"
FILE_NAMES_CONTEXT = "FileNames"

TRANSACTIONS_EXPORT_COLUMNS = [
    QT_TRANSLATE_NOOP("ExportFile", "Title"),
    QT_TRANSLATE_NOOP("ExportFile", "Wallet name"),
    QT_TRANSLATE_NOOP("ExportFile", "Main category"),
    QT_TRANSLATE_NOOP("ExportFile", "Sub category"),
    QT_TRANSLATE_NOOP("ExportFile", "Description"),
    QT_TRANSLATE_NOOP("ExportFile", "Date"),
    QT_TRANSLATE_NOOP("ExportFile", "Operation type"),
    QT_TRANSLATE_NOOP("ExportFile", "Merchant/Payee"),
    QT_TRANSLATE_NOOP("ExportFile", "Amount"),
    QT_TRANSLATE_NOOP("ExportFile", "Currency"),
]

DEF_TRANSACTION_EXPORT_FILE_NAME = QT_TRANSLATE_NOOP("FileNames", "Transactions_Export_{date}.xlsx")

# Importer
IMPORT_TEMPLATE_COLUMNS = [
    QT_TRANSLATE_NOOP("ImportFile", "Title"),
    QT_TRANSLATE_NOOP("ImportFile", "Description"),
    QT_TRANSLATE_NOOP("ImportFile", "Date"),
    QT_TRANSLATE_NOOP("ImportFile", "Operation type"),
    QT_TRANSLATE_NOOP("ImportFile", "Main category"),
    QT_TRANSLATE_NOOP("ImportFile", "Sub category"),
    QT_TRANSLATE_NOOP("ImportFile", "Merchant"),
    QT_TRANSLATE_NOOP("ImportFile", "Amount"),
]

IMPORT_TEMPLATE_HINTS = [
    QT_TRANSLATE_NOOP("ImportFile", "required"),
    QT_TRANSLATE_NOOP("ImportFile", "optional"),
    QT_TRANSLATE_NOOP("ImportFile", "YYYY-MM-DD"),
    QT_TRANSLATE_NOOP("ImportFile", "dropdown"),
    QT_TRANSLATE_NOOP("ImportFile", "from Categories"),
    QT_TRANSLATE_NOOP("ImportFile", "from Categories"),
    QT_TRANSLATE_NOOP("ImportFile", "optional"),
    QT_TRANSLATE_NOOP("ImportFile", "> 0, comma decimal"),
]

IMPORT_CATEGORIES_COLUMNS = [
    QT_TRANSLATE_NOOP("ImportFile", "Operation type"),
    QT_TRANSLATE_NOOP("ImportFile", "Main category"),
    QT_TRANSLATE_NOOP("ImportFile", "Sub category"),
]

IMPORT_TRANSACTIONS_SHEET = QT_TRANSLATE_NOOP("ImportFile", "Transactions")
IMPORT_CATEGORIES_SHEET = QT_TRANSLATE_NOOP("ImportFile", "Categories")
IMPORT_LISTS_SHEET = QT_TRANSLATE_NOOP("ImportFile", "Lists")

IMPORT_DATE_FORMATS = ["%Y-%m-%d", "%d.%m.%Y"]

DEF_IMPORT_TEMPLATE_FILE_NAME = QT_TRANSLATE_NOOP("FileNames", "FinanList_import_template.xlsx")
DEF_IMPORT_EXPORT_FILE_NAME = QT_TRANSLATE_NOOP("FileNames", "FinanList_import_{date}.xlsx")
DEF_CATEGORIES_FILE_NAME = QT_TRANSLATE_NOOP("FileNames", "FinanList_categories_{date}.xlsx")


def file_text(source: str, context: str = IMPORT_CONTEXT) -> str:
    """Return a file text (header, hint, sheet or file name) in the active language.

    Args:
        source (str): Source text from the constants above.
        context (str, optional): Translation context. Defaults to IMPORT_CONTEXT.

    Returns:
        str: Text to write.
    """
    return QCoreApplication.translate(context, source)
