# core/widgets/dialogs.py (or wherever your show_error lives)
from PySide6.QtCore import QCoreApplication
from PySide6.QtWidgets import QMessageBox


def show_confirmation(
    parent,
    message: str,
    title: str | None = None,
    confirm_text: str | None = None,
    cancel_text: str | None = None,
) -> bool:
    """Show a confirmation dialog. Returns True if user confirmed.

    Texts left as None default to "Confirm" / "Yes" / "Cancel" in the active language.
    """
    if title is None:
        title = QCoreApplication.translate("ConfirmationDialog", "Confirm")
    if confirm_text is None:
        confirm_text = QCoreApplication.translate("ConfirmationDialog", "Yes")
    if cancel_text is None:
        cancel_text = QCoreApplication.translate("ConfirmationDialog", "Cancel")
    msg_box = QMessageBox(parent)
    msg_box.setIcon(QMessageBox.Question)
    msg_box.setWindowTitle(title)
    msg_box.setText(message)

    confirm_btn = msg_box.addButton(confirm_text, QMessageBox.AcceptRole)
    cancel_btn = msg_box.addButton(cancel_text, QMessageBox.RejectRole)
    msg_box.setDefaultButton(cancel_btn)

    msg_box.exec()

    return msg_box.clickedButton() == confirm_btn
