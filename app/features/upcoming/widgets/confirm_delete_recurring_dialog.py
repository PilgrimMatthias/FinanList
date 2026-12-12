from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDialog, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from app.core import DialogFooter, PushButton
from app.core.theme.palette import Palette
from app.core.widgets.svg_icon import svg_pixmap


class ConfirmDeleteRecurringDialog(QDialog):
    """
    Confirmation shown before deleting a whole recurring transaction.

    Cancel is the default button, so Enter never deletes.
    """

    def __init__(
        self,
        name: str,
        interval: str = "",
        amount_text: str = "",
        operation: str = "expense",
        pending: int = 1,
        parent: QWidget | None = None,
    ):
        super().__init__(parent)

        # here place variables used in class
        self.name = name
        self.interval = interval
        self.amount_text = amount_text
        self.operation = operation
        self.pending = pending

        self._init_view()

    def _init_view(self):
        """Build icon, texts and the Cancel / Delete footer."""
        self.setObjectName("confirmDeleteDialog")
        self.setWindowTitle("Delete recurring transaction")
        self.setModal(True)
        self.setFixedWidth(440)

        # Icon
        icon_label = QLabel(self)
        icon_label.setObjectName("confirmDeleteIcon")
        icon_label.setFixedSize(44, 44)
        icon_label.setPixmap(svg_pixmap("trash", Palette.hex("danger"), 22))

        # Title
        title_label = QLabel("Delete recurring transaction?", self)
        title_label.setObjectName("confirmDeleteTitle")

        # Summary: name, interval pill, amount
        name_label = QLabel(self.name, self)
        name_label.setObjectName("dueRowTitle")

        summary_layout = QHBoxLayout()
        summary_layout.setContentsMargins(0, 0, 0, 0)
        summary_layout.setSpacing(8)
        summary_layout.addWidget(name_label)

        if self.interval:
            interval_label = QLabel(self.interval, self)
            interval_label.setObjectName("dueRowInterval")
            summary_layout.addWidget(interval_label)

        if self.amount_text:
            amount_label = QLabel(self.amount_text, self)
            amount_label.setObjectName("dueRowAmount")
            amount_label.setProperty("operation", self.operation)
            summary_layout.addWidget(amount_label)

        summary_layout.addStretch()

        # Body
        body_label = QLabel(self._body_text(), self)
        body_label.setObjectName("confirmDeleteBody")
        body_label.setWordWrap(True)

        text_layout = QVBoxLayout()
        text_layout.setSpacing(10)
        text_layout.addWidget(title_label)
        text_layout.addLayout(summary_layout)
        text_layout.addWidget(body_label)

        body_layout = QHBoxLayout()
        body_layout.setContentsMargins(24, 24, 24, 24)
        body_layout.setSpacing(16)
        body_layout.addWidget(icon_label, 0, Qt.AlignmentFlag.AlignTop)
        body_layout.addLayout(text_layout, 1)

        # Footer
        self.cancel_btn = PushButton(
            text="Cancel",
            width=100,
            font_size=9,
            alternate_look=True,
            on_click=self.reject,
        )
        self.delete_btn = PushButton(
            text="Delete recurring",
            width=160,
            font_size=9,
            object_name="dangerButton",
            on_click=self.accept,
        )
        self.delete_btn.setAutoDefault(False)
        self.cancel_btn.setAutoDefault(True)
        self.cancel_btn.setDefault(True)

        footer = DialogFooter(self.cancel_btn, self.delete_btn, parent=self)

        # Main layout
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        main_layout.addLayout(body_layout)
        main_layout.addWidget(footer)

        self.cancel_btn.setFocus()

    # helpers
    def _body_text(self) -> str:
        """
        Build the explanation text for the number of pending occurrences.

        Returns:
            str: Body text.
        """
        if self.pending == 1:
            occurrences = "the 1 pending occurrence will be removed"
        else:
            occurrences = f"the {self.pending} pending occurrences will be removed"

        return f"No new occurrences will be created, and {occurrences}. Past transactions stay in History."
