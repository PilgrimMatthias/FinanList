from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QDialog, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from app.core import DialogFooter, HLine, PushButton, TextInput, show_error
from app.core.app_state import AppState
from app.core.exceptions import ValidationError
from app.core.localization import Retranslatable
from app.core.utils import cast_str_to_datetime, format_balance

from .service import ProfileService
from .widgets.delete_user_dialog import DeleteUserDialog


class ProfileView(Retranslatable, QDialog):
    user_deleted = Signal()  # the active user was deleted - log out

    def __init__(
        self, profile_service: ProfileService, app_state: AppState, parent=None
    ):
        super().__init__(parent)
        self.profile_service = profile_service
        self.app_state = app_state
        self.user = None
        self.user_profile = None
        self.profile_summary = None
        self._member_since = None  # formatted creation date

        self.app_state.user_changed.connect(self._reload)

        self._init_view()

    def _init_view(self):
        self.setFixedSize(500, 500)

        self.title_label = title_label = QLabel(self)
        title_label.setObjectName("profileDialogTitle")
        title_label.setAlignment(Qt.AlignmentFlag.AlignLeft)

        subtitle_label = QLabel(self)
        subtitle_label.setText("")
        subtitle_label.setObjectName("profileDialogSubtitle")
        subtitle_label.setAlignment(Qt.AlignmentFlag.AlignLeft)
        subtitle_label.hide()  # no subtitle in the design

        icon_widget = QWidget(self)
        icon_layout = QHBoxLayout(icon_widget)
        icon_layout.setSpacing(16)
        icon_layout.setContentsMargins(0, 8, 0, 8)

        self.profile_circle = QLabel(self)
        self.profile_circle.setText("N")
        self.profile_circle.setFixedSize(80, 80)
        self.profile_circle.setObjectName("profileDialogInitial")
        self.profile_circle.setAlignment(Qt.AlignmentFlag.AlignCenter)

        name_widget = QWidget(self)
        name_layout = QVBoxLayout(name_widget)
        name_layout.setSpacing(4)
        name_layout.setContentsMargins(0, 0, 0, 0)

        self.name_label = QLabel(self)
        self.name_label.setObjectName("profileDialogNameLabel")
        self.name_label.setText("Name")

        self.member_label = QLabel(self)
        self.member_label.setObjectName("profileDialogMemberLabel")

        name_layout.addWidget(self.name_label)
        name_layout.addWidget(self.member_label)

        icon_layout.addWidget(self.profile_circle)
        icon_layout.addWidget(name_widget)
        icon_layout.addStretch()

        self.name_edit = TextInput(self, default_text="Name")
        self.name_edit.text_input.textEdited.connect(self._check_user_changes)
        self.name_edit.text_input.textEdited.connect(self._update_name)

        self.changes_label = QLabel(self)
        self.changes_label.setObjectName("profileUnsaved")
        self.changes_label.hide()

        self.cancel_btn = cancel_btn = PushButton(
            width=100,
            object_name="dangerButton",
            on_click=lambda: self.close(),
        )
        self.save_btn = save_btn = PushButton(
            width=90,
            object_name="primaryButton",
            on_click=self._save_profile,
        )

        self.delete_btn = PushButton(
            width=120,
            object_name="dangerButton",
            on_click=self._delete_user,
        )

        footer = DialogFooter(self.delete_btn, cancel_btn, save_btn, parent=self)
        footer.buttons_layout.insertWidget(0, self.changes_label)

        body = QWidget(self)
        body_layout = QVBoxLayout(body)
        body_layout.setSpacing(16)
        body_layout.setContentsMargins(24, 24, 24, 8)
        body_layout.addWidget(title_label)
        body_layout.addWidget(subtitle_label)
        body_layout.addWidget(icon_widget)
        body_layout.addWidget(self.name_edit)
        body_layout.addStretch()

        # Main layout
        main_layout = QVBoxLayout(self)
        main_layout.setSpacing(0)
        main_layout.setContentsMargins(0, 0, 0, 0)

        # Add widgets
        main_layout.addWidget(body)
        main_layout.addWidget(footer)

        self.retranslate_ui()

    def retranslate_ui(self) -> None:
        """Set every text of the dialog in the active language."""
        self.title_label.setText(self.tr("Profile"))
        self.name_edit.set_label(self.tr("Name"))
        self.changes_label.setText(self.tr("Unsaved changes"))
        self.cancel_btn.setText(self.tr("Cancel"))
        self.save_btn.setText(self.tr("Save"))
        self.delete_btn.setText(self.tr("Delete user"))
        self._update_member_label()

    def _update_member_label(self) -> None:
        """Set the "Member since <date>" line."""
        date_text = self._member_since or "1 January 1990"
        self.member_label.setText(self.tr("Member since {0}").format(date_text))

    def _reload(self, user_id: int = None):
        """Reload UI"""
        user_id = user_id or self.app_state.active_user_id
        if user_id is None:
            return

        self.user = self.profile_service.get_user(user_id=user_id)
        self.user_profile = self.profile_service.get_user_profile(user_id=user_id)
        self.profile_circle.setText(self.user.name[0] if self.user.name else "?")
        self.name_edit.text_input.setText(self.user.name)
        self.name_label.setText(self.user.name)

        created_at = cast_str_to_datetime(self.user.created_at, "%Y-%m-%d %H:%M:%S")
        self._member_since = created_at.strftime('%d %B %Y')
        self._update_member_label()

    def showEvent(self, event):
        """Override show with reload mechanism"""
        super().showEvent(event)
        self._reload()

    def _update_name(self):
        """Updates name label and profile initial"""
        name = self.name_edit.get_value()
        self.name_label.setText(str(name).capitalize())
        self.profile_circle.setText(str(name)[0].upper() if name else "?")

    def _check_user_changes(self):
        """Checks user changes to all fields"""
        if self.user is None or self.user_profile is None:
            return

        name = self.name_edit.get_value()

        changes = False
        if name != self.user.name:
            changes = True

        self.changes_label.setVisible(changes)

    def _save_profile(self):
        """Saves user changes to profile"""
        self._update_name()

        name = self.name_edit.get_value()
        try:
            self.profile_service.update_profile(
                user_id=self.user.id,
                name=name,
                currency=self.user_profile.currency.value,
            )

            self._reload()
        except ValidationError as e:
            show_error(self, str(e))

        self._check_user_changes()

    def _delete_user(self):
        """Ask for DELETE confirmation, then delete the user with all their data and log out."""
        if self.user is None:
            return
        if not DeleteUserDialog.confirm(self, self.user.name):
            return

        try:
            self.profile_service.delete_user(user_id=self.user.id)
        except ValidationError as e:
            show_error(self, str(e))
            return

        self.user = None
        self.user_profile = None
        self.close()
        self.user_deleted.emit()
