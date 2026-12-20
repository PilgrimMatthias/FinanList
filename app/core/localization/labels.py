from PySide6.QtCore import QCoreApplication, QT_TRANSLATE_NOOP

from app.core.enums import OperationType, RecurrenceInterval

from .catalog import match_source

_CONTEXT = "Labels"

_OPERATION_TYPES = {
    OperationType.INCOME: QT_TRANSLATE_NOOP("Labels", "Income"),
    OperationType.EXPENSE: QT_TRANSLATE_NOOP("Labels", "Expense"),
    OperationType.INVESTMENT: QT_TRANSLATE_NOOP("Labels", "Investment"),
    OperationType.SAVING: QT_TRANSLATE_NOOP("Labels", "Saving"),
}

_RECURRENCE_INTERVALS = {
    RecurrenceInterval.DOES_NOT_REPEAT: QT_TRANSLATE_NOOP("Labels", "Does not repeat"),
    RecurrenceInterval.DAILY: QT_TRANSLATE_NOOP("Labels", "Daily"),
    RecurrenceInterval.WEEKLY: QT_TRANSLATE_NOOP("Labels", "Weekly"),
    RecurrenceInterval.MONTHLY: QT_TRANSLATE_NOOP("Labels", "Monthly"),
    RecurrenceInterval.YEARLY: QT_TRANSLATE_NOOP("Labels", "Yearly"),
}


UNCATEGORIZED = "Uncategorized"
_UNCATEGORIZED_LABEL = QT_TRANSLATE_NOOP("Labels", "Uncategorized")


def tr(text: str, context: str = _CONTEXT) -> str:
    """Translate a string marked with ``QT_TRANSLATE_NOOP``.

    Args:
        text (str): Source (English) text.
        context (str, optional): Translation context. Defaults to "Labels".

    Returns:
        str: Text in the active language.
    """
    return QCoreApplication.translate(context, text)


def operation_type_label(operation_type: OperationType | str | None) -> str:
    """Return the display text of an operation type.

    Args:
        operation_type (OperationType | str | None): Enum member or its value.

    Returns:
        str: Translated name, or an empty string for None.
    """
    if not operation_type:
        return ""
    try:
        source = _OPERATION_TYPES[OperationType(operation_type)]
    except ValueError:
        return str(operation_type)
    return tr(source)


def category_name_label(name: str | None) -> str:
    """Return the display text of a category name.

    Only the protected "Uncategorized" category is translated; user category
    names are shown as typed. Never use the result to look a category up.

    Args:
        name (str | None): Category name as stored in the database.

    Returns:
        str: Text to display.
    """
    if name == UNCATEGORIZED:
        return tr(_UNCATEGORIZED_LABEL)
    return name or ""


def recurrence_label(interval: RecurrenceInterval | str | None) -> str:
    """Return the display text of a recurrence interval.

    Args:
        interval (RecurrenceInterval | str | None): Enum member or its value.

    Returns:
        str: Translated name, or an empty string for None.
    """
    if not interval:
        return ""
    try:
        source = _RECURRENCE_INTERVALS[RecurrenceInterval(interval)]
    except ValueError:
        return str(interval)
    return tr(source)


def operation_type_labels() -> list[str]:
    """Return the display texts of all operation types, in enum order.

    Returns:
        list[str]: Translated names in the active language.
    """
    return [tr(_OPERATION_TYPES[operation]) for operation in OperationType]


def parse_operation_type(text: str | None) -> OperationType | None:
    """Read an operation type written in any supported language.

    Accepts the stored enum value ("Expense") and the display name in every
    language ("Wydatek"), ignoring case and extra whitespace.

    Args:
        text (str | None): Text typed by the user or read from a file.

    Returns:
        OperationType | None: Matching operation type, or None when unknown.
    """
    if not text:
        return None
    source = match_source(text, _CONTEXT, list(_OPERATION_TYPES.values()))
    if source is None:
        return None
    return next(op for op, label in _OPERATION_TYPES.items() if label == source)
