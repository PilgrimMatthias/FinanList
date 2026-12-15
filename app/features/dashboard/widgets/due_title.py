from PySide6.QtCore import Signal, Qt
from PySide6.QtWidgets import QVBoxLayout, QLabel, QFrame
from app.core.widgets.buttons import PushButton
from app.core.localization import Retranslatable


class DueTile(Retranslatable, QFrame):
    """
    Due tile is tile that shows number of due transaction with possibility to launch upcomings dialog.

    """
    review_signal = Signal()

    def __init__(self, due_count:int = 0, parent=None):
        super().__init__(parent=parent)

        self._due_count = due_count

        self.setObjectName("dueTile")
        self.setProperty("alert", "true" if self._due_count > 0 else "false")
        self.style().unpolish(self)
        self.style().polish(self)

        self.top_title = QLabel(self)
        self.top_title.setObjectName("dueTileLabel")

        self.due_num_label = QLabel(self)
        self.due_num_label.setObjectName("dueTileDueNum")
        self.due_num_label.setProperty("alert", "true" if self._due_count > 0 else "false")
        self.due_num_label.style().unpolish(self.due_num_label)
        self.due_num_label.style().polish(self.due_num_label)
        
        self.bottom_label = QLabel(self)
        self.bottom_label.setObjectName("dueTileBottom")

        self.review_btn = PushButton(
            width=90,
            height=32,
            font_size=8,
            alternate_look=True,
            on_click=lambda: self.review_signal.emit()
        )
        self.review_btn.hide()

        # Main layout
        main_layout = QVBoxLayout(self)
        main_layout.setSpacing(5)
        main_layout.setContentsMargins(20, 20, 20, 20)

        # Add widgets
        main_layout.addWidget(self.top_title)
        main_layout.addWidget(self.due_num_label)
        main_layout.addWidget(self.bottom_label)
        main_layout.addWidget(self.review_btn, alignment=Qt.AlignmentFlag.AlignLeft)
        main_layout.addStretch()

        self.retranslate_ui()

    def retranslate_ui(self) -> None:
        """Set every text in the active language."""
        self.top_title.setText(self.tr("NEEDS ATTENTION"))
        self.review_btn.setText(self.tr("Review"))
        self.set_data(self._due_count)


    def set_data(self, due_count:int):
        """Set's data"""
        self._due_count = due_count
        if self._due_count == 0:
            self.due_num_label.setText(self.tr("All caught up"))
            self.bottom_label.setText(self.tr("no recurring transactions due"))
            self.review_btn.hide()
        else:
            self.due_num_label.setText(self.tr("%n due", "", self._due_count))
            self.bottom_label.setText(
                self.tr("recurring transaction(s)", "", self._due_count)
            )
            self.review_btn.show()

        self.due_num_label.setProperty("alert", "true" if self._due_count > 0 else "false")
        self.due_num_label.style().unpolish(self.due_num_label)
        self.due_num_label.style().polish(self.due_num_label)

        self.setProperty("alert", "true" if self._due_count > 0 else "false")
        self.style().unpolish(self)
        self.style().polish(self)
