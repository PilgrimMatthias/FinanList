from PySide6.QtCore import QSize, Qt, QTimer, Signal
from PySide6.QtWidgets import (
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from app.core.localization import Retranslatable
from app.core.theme.palette import Palette, palette_signals
from app.core.widgets.svg_icon import svg_icon, svg_pixmap

from .service import HelpService
from .widgets.value_row import ValueRow
from app.config import HELP_DIALOG_WIDTH


BADGE_SIZE = 44
BADGE_ICON_SIZE = 22
SMALL_ICON = QSize(16, 16)
COPIED_FEEDBACK_MS = 1500


class HelpContactDialog(Retranslatable, QDialog):
    """Short modal that shows how to reach the developer: e-mail and GitHub.

    The e-mail row is hidden while no contact e-mail is configured.

    Signals:
        show_welcome_requested: The user asked to see the welcome tour again.
    """

    show_welcome_requested = Signal()

    def __init__(
        self, service: HelpService | None = None, parent: QWidget | None = None
    ):
        super().__init__(parent)

        self._service = service or HelpService()
        self._copied = False
        self._copy_timer = QTimer(self)

        self._init_view()

        self._refresh_icons()
        palette_signals.changed.connect(self._on_theme_changed)
        self.finished.connect(self._disconnect_theme)
        self.retranslate_ui()

    def _init_view(self):
        """Build the header, the contact rows, the notes and the footer."""
        self.setObjectName("helpContactDialog")
        self.setModal(True)
        self.setFixedWidth(HELP_DIALOG_WIDTH)

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # Header: badge + title
        header = QHBoxLayout()
        header.setContentsMargins(24, 24, 24, 16)
        header.setSpacing(14)

        self.badge = QLabel(self)
        self.badge.setObjectName("helpBadge")
        self.badge.setFixedSize(BADGE_SIZE, BADGE_SIZE)
        header.addWidget(self.badge)

        self.title = QLabel(self)
        self.title.setObjectName("helpTitle")
        header.addWidget(self.title, 1)
        root.addLayout(header)

        # Body: intro, e-mail, GitHub, offline note, welcome tour link
        body = QVBoxLayout()
        body.setContentsMargins(24, 0, 24, 24)
        body.setSpacing(14)

        self.intro = QLabel(self)
        self.intro.setObjectName("helpIntro")
        self.intro.setWordWrap(True)
        body.addWidget(self.intro)

        self.copy_btn = self._small_button()
        self.copy_btn.clicked.connect(self._copy_email)
        self.email_row = ValueRow("mail", self._service.email, self.copy_btn, self)
        self.email_row.setVisible(self._service.has_email())
        body.addWidget(self.email_row)

        self.open_btn = self._small_button()
        self.open_btn.clicked.connect(self._service.open_github)
        self.github_row = ValueRow(
            "code", self._service.github_display(), self.open_btn, self
        )
        body.addWidget(self.github_row)

        self.offline_note = QLabel(self)
        self.offline_note.setObjectName("helpOfflineNote")
        self.offline_note.setWordWrap(True)
        body.addWidget(self.offline_note)

        self.tour_btn = QPushButton(self)
        self.tour_btn.setObjectName("linkButton")
        self.tour_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.tour_btn.setSizePolicy(
            QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Fixed
        )
        self.tour_btn.clicked.connect(self._show_welcome)
        body.addWidget(self.tour_btn)
        root.addLayout(body)

        # Footer: app name / version + Close
        footer = QFrame(self)
        footer.setObjectName("helpFooter")
        footer_layout = QHBoxLayout(footer)
        footer_layout.setContentsMargins(24, 14, 24, 14)

        self.version_label = QLabel(self._service.app_label(), footer)
        self.version_label.setObjectName("helpVersion")
        footer_layout.addWidget(self.version_label, 1)

        self.footer_close_btn = QPushButton(footer)
        self.footer_close_btn.setObjectName("secondaryButton")
        self.footer_close_btn.setFixedHeight(40)
        self.footer_close_btn.setMinimumWidth(80)
        self.footer_close_btn.setDefault(True)
        self.footer_close_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.footer_close_btn.clicked.connect(self.accept)
        footer_layout.addWidget(self.footer_close_btn)
        root.addWidget(footer)

        self._copy_timer.setSingleShot(True)
        self._copy_timer.setInterval(COPIED_FEEDBACK_MS)
        self._copy_timer.timeout.connect(self._reset_copy)

    # ui manipulations
    def retranslate_ui(self) -> None:
        """Set every dialog text in the active language."""
        self.setWindowTitle(self.tr("Help & contact"))
        self.title.setText(self.tr("Help & contact"))
        self.intro.setText(self._intro_text())

        self.email_row.set_label(self.tr("E-mail"))
        self.copy_btn.setToolTip(self.tr("Copy e-mail address"))
        self._apply_copy_text()

        self.github_row.set_label(self.tr("GitHub"))
        self.open_btn.setText(" " + self.tr("Open"))
        self.open_btn.setToolTip(self.tr("Open in your web browser"))

        self.offline_note.setText(
            self.tr(
                "FinanList runs fully offline. Open uses your own web browser."
            )
        )
        self.tour_btn.setText(self.tr("Show the welcome tour again →"))
        self.footer_close_btn.setText(self.tr("Close"))

    def _copy_email(self) -> None:
        """Copy the e-mail and show "Copied" with a check for a moment."""
        self._service.copy_email()
        self._copied = True
        self._apply_copy_text()
        self._apply_copy_icon()
        self._copy_timer.start()

    def _reset_copy(self) -> None:
        """Bring the Copy button back after the "Copied" feedback."""
        self._copied = False
        self._apply_copy_text()
        self._apply_copy_icon()

    def _show_welcome(self) -> None:
        """Close the dialog and ask for the welcome tour."""
        self.accept()
        self.show_welcome_requested.emit()

    # helpers
    def _small_button(self) -> QPushButton:
        """Create an 88 x 40 secondary button with a 16 px icon (Copy / Open).

        Returns:
            QPushButton: Button without text; texts are set in retranslate_ui.
        """
        button = QPushButton(self)
        button.setObjectName("secondaryButton")
        button.setProperty("size", "small")
        button.setFixedHeight(40)
        button.setMinimumWidth(88)
        button.setIconSize(SMALL_ICON)
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        return button

    def _intro_text(self) -> str:
        """Return the intro text for the configured contact options.

        Returns:
            str: Intro in the active language.
        """
        if self._service.has_email():
            text = self.tr(
                "Questions, ideas or found a bug? Write to me by e-mail or open an issue on GitHub."
            )
        else:
            text = self.tr("Questions, ideas or found a bug? Open an issue on GitHub.")
        if self._service.has_version():
            text += " " + self.tr("For bugs, include the app version shown below.")
        return text

    def _apply_copy_text(self) -> None:
        """Set the Copy button text for its current state."""
        self.copy_btn.setText(
            " " + (self.tr("Copied") if self._copied else self.tr("Copy"))
        )

    def _apply_copy_icon(self) -> None:
        """Set the Copy button icon (copy or check) for its current state."""
        self.copy_btn.setIcon(
            svg_icon(
                "check" if self._copied else "copy", Palette.hex("accent"), size=16
            )
        )

    def _refresh_icons(self) -> None:
        """Recolour all icons for the current theme."""
        primary = Palette.hex("accent")
        self.badge.setPixmap(svg_pixmap("help", primary, BADGE_ICON_SIZE))
        self.open_btn.setIcon(svg_icon("external_link", primary, size=16))
        self._apply_copy_icon()
        self.email_row.refresh_icon()
        self.github_row.refresh_icon()

    def _on_theme_changed(self, _theme: str) -> None:
        """Recolour icons after a theme switch.

        Args:
            _theme (str): New theme name (unused).
        """
        self._refresh_icons()

    def _disconnect_theme(self, _result: int) -> None:
        """Stop listening to theme changes once the dialog is closed.

        Args:
            _result (int): Dialog result code (unused).
        """
        try:
            palette_signals.changed.disconnect(self._on_theme_changed)
        except (RuntimeError, TypeError):
            pass
