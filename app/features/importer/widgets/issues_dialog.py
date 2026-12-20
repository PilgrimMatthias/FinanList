from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QFrame,
)

from app.core import PushButton
from ..models import RowIssue


class ImportIssuesDialog(QDialog):
    """Lists invalid importer cells: "Row N  Field — message"."""

    BACK = 0
    DISCARD = 1

    def __init__(
        self,
        issues: list[RowIssue],
        column_names: list[str],
        from_close: bool = False,
        parent=None,
    ):
        """
        Args:
            issues (list[RowIssue]): validation problems.
            column_names (list[str]): column names used as field labels.
            from_close (bool, optional): show "Discard rows and close" button. Defaults to False.
            parent (QWidget, optional): parent. Defaults to None.
        """
        super().__init__(parent)

        self.issues = issues
        self.column_names = column_names
        self.from_close = from_close
        self.choice = self.BACK

        self._init_view()

    def _init_view(self):
        self.setObjectName("importerIssuesDialog")
        self.setWindowTitle(self.tr("Rows need attention"))
        self.setModal(True)
        self.setMinimumWidth(560)

        bad_rows = len({issue.row for issue in self.issues})

        # Header
        title = QLabel(self.tr("%n row(s) need attention", "", bad_rows), self)
        title.setObjectName("importerIssuesTitle")

        intro_text = self.tr(
            "Nothing was added yet. Fix the cells listed below - they are also marked red in the table (hover a cell to see what's wrong)."
        )
        if self.from_close:
            intro_text += " " + self.tr("You can also discard all rows and close the importer.")
        intro = QLabel(intro_text, self)
        intro.setObjectName("importerIssuesIntro")
        intro.setWordWrap(True)

        # Issues list
        issues_list = QListWidget(self)
        issues_list.setObjectName("importerIssuesList")
        issues_list.setFocusPolicy(Qt.NoFocus)
        issues_list.setSelectionMode(QListWidget.NoSelection)
        for issue in self.issues:
            text = self.tr("Row {0}   {1} — {2}").format(
                issue.row + 1, self._field_name(issue.column), issue.message
            )
            item = QListWidgetItem(text)
            item.setToolTip(issue.message)
            issues_list.addItem(item)
        issues_list.setMaximumHeight(260)

        # Footer
        separator = QFrame(self)
        separator.setObjectName("importerIssuesSeparator")
        separator.setFrameShape(QFrame.HLine)

        buttons_layout = QHBoxLayout()
        buttons_layout.addStretch()

        if self.from_close:
            discard_btn = PushButton(
                text=self.tr("Discard rows and close"),
                width=190,
                height=36,
                object_name="dangerButton",
                on_click=self._on_discard,
            )
            buttons_layout.addWidget(discard_btn)

        back_btn = PushButton(
            text=self.tr("Back to editing"),
            width=150,
            height=36,
            on_click=self.reject,
        )
        back_btn.setDefault(True)
        buttons_layout.addWidget(back_btn)

        # Main layout
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 18, 20, 18)
        layout.setSpacing(10)
        layout.addWidget(title)
        layout.addWidget(intro)
        layout.addWidget(issues_list)
        layout.addWidget(separator)
        layout.addLayout(buttons_layout)

    # ui manipulations
    def _on_discard(self):
        """Close dialog with discard choice"""
        self.choice = self.DISCARD
        self.accept()

    # helpers
    def _field_name(self, column: int) -> str:
        """
        Column name without "(optional)" suffix.

        Args:
            column (int): column index.

        Returns:
            str: field name.
        """
        return self.column_names[column].replace(" (optional)", "")
