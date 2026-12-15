from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDialog, QLabel, QVBoxLayout, QWidget

from app.core.widgets.buttons import PushButton
from app.core.widgets.dialog_footer import DialogFooter
from app.core.widgets.text_input import TextInput

CONFIRM_WORD = "DELETE"


class DeleteUserDialog(QDialog):
    """Confirmation for deleting a user: the Yes button unlocks only after typing DELETE."""

    def __init__(self, user_name: str, parent=None):
        super().__init__(parent)

        # here place variables used in class
        self._user_name = user_name

        self._init_view()

    def _init_view(self):
        """Build the title, warning, confirmation input and Yes / No footer."""
        self.setWindowTitle(self.tr("Delete user"))
        self.setModal(True)
        self.setFixedWidth(440)

        title_label = QLabel(self.tr("Delete user"), self)
        title_label.setObjectName("dueDialogTitle")
        title_label.setAlignment(Qt.AlignmentFlag.AlignLeft)

        message_label = QLabel(self)
        message_label.setObjectName("inputSubLabel")
        message_label.setWordWrap(True)
        message_label.setTextFormat(Qt.TextFormat.RichText)
        message_label.setText(
            self.tr(
                "Are you sure you want to delete user <b>{0}</b>? This action is irreversible and will delete all the transactions, wallets and categories for this user."
            ).format(self._user_name)
        )

        self.confirm_input = TextInput(
            self,
            # The confirmation word itself is not translated: it is compared as typed
            text=self.tr("Type {0} to confirm").format(CONFIRM_WORD),
            placeholder=CONFIRM_WORD,
        )
        self.confirm_input.text_input.textChanged.connect(self._update_yes_state)
        self.confirm_input.text_input.returnPressed.connect(self._try_accept)

        self.no_btn = PushButton(
            text=self.tr("No"), width=100, alternate_look=True, on_click=self.reject
        )
        self.yes_btn = PushButton(
            text=self.tr("Yes, delete"), width=120, object_name="dangerButton", on_click=self._try_accept
        )
        self.no_btn.setDefault(True)
        self.no_btn.setAutoDefault(True)
        self.yes_btn.setAutoDefault(False)

        body = QWidget(self)
        body_layout = QVBoxLayout(body)
        body_layout.setContentsMargins(24, 24, 24, 8)
        body_layout.setSpacing(12)
        body_layout.addWidget(title_label)
        body_layout.addWidget(message_label)
        body_layout.addSpacing(4)
        body_layout.addWidget(self.confirm_input)

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        main_layout.addWidget(body)
        main_layout.addWidget(DialogFooter(self.no_btn, self.yes_btn, parent=self))

        self._update_yes_state()
        self.confirm_input.text_input.setFocus()

    # ui manipulations
    @staticmethod
    def confirm(parent, user_name: str) -> bool:
        """Show the dialog and return whether deletion was confirmed.

        Args:
            parent (QWidget): Parent widget for the modal dialog.
            user_name (str): Name shown in the warning.

        Returns:
            bool: True when DELETE was typed and Yes clicked.
        """
        dialog = DeleteUserDialog(user_name=user_name, parent=parent)
        return dialog.exec() == QDialog.DialogCode.Accepted

    def _update_yes_state(self):
        """Enable Yes only while the input says DELETE."""
        self.yes_btn.setEnabled(self._is_confirmed())

    def _try_accept(self):
        """Accept only when confirmed (Enter in the field does nothing otherwise)."""
        if self._is_confirmed():
            self.accept()

    # helpers
    def _is_confirmed(self) -> bool:
        """Check the typed confirmation word.

        Returns:
            bool: True when the input is exactly DELETE (case-sensitive, spaces stripped).
        """
        return self.confirm_input.text_input.text().strip() == CONFIRM_WORD
