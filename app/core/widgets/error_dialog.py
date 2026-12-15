from PySide6.QtCore import QCoreApplication
from PySide6.QtWidgets import QMessageBox


def show_error(parent, message: str, title: str | None = None):
    """
    Show error dialog

    Args:
        message (str): message for error box
        title (str, optional): title for error box. Defaults to "Error"
            in the active language.
    """
    if title is None:
        title = QCoreApplication.translate("ErrorDialog", "Error")
    QMessageBox.warning(parent, title, message)
