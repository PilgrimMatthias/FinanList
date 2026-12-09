from PySide6.QtWidgets import QDialog, QVBoxLayout, QLabel, QWidget, QHBoxLayout, QScrollArea, QFrame
from PySide6.QtCore import Qt
from app.core.widgets.line_frames import HLine
from app.core.widgets.buttons import PushButton
from app.core.widgets.dialog_footer import DialogFooter
from app.core.widgets.combo_box import ComboBox
from app.core.widgets.radio_input import RadioInput
from app.core.widgets.toggle_switch import SwitchInput
from .service import SettingsService
from ..welcome import WelcomeShowButton
from app.core.app_state import AppState

_THEMES = [["dark", "dark"], ["light", "light"]]
_SECTIONS = [[0, "Dashboard"], [1, "Analysis"], [2, "History"], [3, "Upcoming"], [4, "Investment"], [5, "Upcoming"], [6, "Categories"]]
_ROWS_PER_PAGE = [[50, "50"], [100, "100"], [150, "150"]]
_LANGUAGES = [["en", "English"]]
_DATE_FORMATS = [["%d.%m.%Y", "DD.MM.YYYY"], ["%d-%m-%Y", "DD-MM-YYYY"]]

class SettingsView(QDialog):
    def __init__(self, service: SettingsService, app_state: AppState, user_name_provider=None, parent=None):
        super().__init__(parent)

        self.service = service
        self.app_state = app_state
        self.user_name_provider = user_name_provider  # active user's name for the welcome tour

        self._init_window()

    def _init_window(self):
        self.setFixedSize(450,600)
        self.setObjectName("settingsDialog")

        title_label = QLabel(self)
        title_label.setText("Settings")
        title_label.setObjectName("settingsDialogTitle")
        title_label.setAlignment(Qt.AlignmentFlag.AlignLeft)

        subtitle_label = QLabel(self)
        subtitle_label.setText("Preferences for the application")
        subtitle_label.setObjectName("settingsDialogSubtitle")
        subtitle_label.setAlignment(Qt.AlignmentFlag.AlignLeft)

        scroll_area = QScrollArea(self)
        scroll_area.setWidgetResizable(True)
        scroll_area.setFrameShape(QFrame.NoFrame)
        scroll_area.setObjectName("settingsScrollArea")

        settings_widget = QWidget()
        settings_layout = QVBoxLayout(settings_widget)
        settings_layout.setSpacing(8)
        settings_layout.setContentsMargins(24, 8, 24, 16)

        scroll_area.setWidget(settings_widget)

        # Appearance
        appearance_label = QLabel()
        appearance_label.setText("APPEARANCE")
        appearance_label.setObjectName("settingsSectionLabel")


        self.theme_box = ComboBox(
            values=_THEMES,
            text="Theme",
            default_value=self.service.get_theme(),
            on_change=self._set_theme
        )

        # Startup
        startup_label = QLabel()
        startup_label.setText("STARTUP")
        startup_label.setObjectName("settingsSectionLabel")


        self.remeber_last_user_input = SwitchInput(
            text="Remember last user",
            sub_text="Skip the profile picker next launch",
            default_value=self.service.get_remember_last_user(),
            on_change=self.service.set_remember_last_user,
        )
        self.remeber_last_user_input.label.setObjectName("formSectionLabel")
        self.startup_box = ComboBox(
            values=_SECTIONS,
            text="Open on",
            default_value=self._set_default_section_text(self.service.get_default_page()),
            on_change=self.service.set_default_page
        )

        # Data
        data_label = QLabel()
        data_label.setText("DATA")
        data_label.setObjectName("settingsSectionLabel")


        rows_page_box = ComboBox(
            values=_ROWS_PER_PAGE,
            text="Rows per page",
            sub_text="History and Upcoming tables",
            default_value=str(self.service.get_page_size()),
            on_change=self._set_page_size
        )
        # helper text sits under the box
        rows_page_box.widget_layout.removeWidget(rows_page_box.sub_label)
        rows_page_box.widget_layout.addWidget(rows_page_box.sub_label)

        # Regional
        regional_label = QLabel()
        regional_label.setText("REGIONAL")
        regional_label.setObjectName("settingsSectionLabel")


        self.language_box = ComboBox(
            values=_LANGUAGES,
            text="Language",
            default_value=[lang[1] for lang in _LANGUAGES if lang[0] == self.service.get_language()][0],
            on_change=self._set_language
        )

        self.date_format_box = ComboBox(
            values=_DATE_FORMATS,
            text="Date format",
            default_value=[date_f[1] for date_f in _DATE_FORMATS if date_f[0] == self.service.get_date_format()][0],
            on_change=self._set_date_format
        )

        # Help
        help_label = QLabel()
        help_label.setText("HELP")
        help_label.setObjectName("settingsSectionLabel")

        self.welcome_btn = WelcomeShowButton(
            user_name_provider=self.user_name_provider, parent=self
        )

        # Sections: overline, fields; a rule *between* sections
        sections = [
            (appearance_label, [self.theme_box]),
            (startup_label, [self.remeber_last_user_input, self.startup_box]),
            (data_label, [rows_page_box]),
            (regional_label, [self.language_box, self.date_format_box]),
            (help_label, [self.welcome_btn]),
        ]
        for idx, (label, fields) in enumerate(sections):
            if idx > 0:
                settings_layout.addSpacing(8)
                settings_layout.addWidget(HLine())
                settings_layout.addSpacing(8)
            settings_layout.addWidget(label)
            for field in fields:
                settings_layout.addWidget(field)
        settings_layout.addStretch()


        close_btn = PushButton(
            text="Close",
            width=100,
            alternate_look=True,
            on_click=lambda: self.close()
        )

        header = QWidget(self)
        header_layout = QVBoxLayout(header)
        header_layout.setSpacing(4)
        header_layout.setContentsMargins(24, 24, 24, 8)
        header_layout.addWidget(title_label)
        header_layout.addWidget(subtitle_label)

        # Main layout
        main_layout = QVBoxLayout(self)
        main_layout.setSpacing(0)
        main_layout.setContentsMargins(0, 0, 0, 0)

        # Add widgets
        main_layout.addWidget(header)
        main_layout.addWidget(scroll_area)
        main_layout.addWidget(DialogFooter(close_btn, parent=self))


    # Helpers
    def _set_default_section_text(self, section_num:int):
        return [section[1] for section in _SECTIONS if section[0] == section_num][0]

    # Setters
    def _set_theme(self):
        self.service.set_theme(self.theme_box.get_value())

    def _set_page_size(self, idx):
        self.service.set_page_size(_ROWS_PER_PAGE[idx][0])

    def _set_language(self):
        selected = self.language_box.get_value()
        lang = [lang[0] for lang in _LANGUAGES if lang[1] == selected][0]
        self.service.set_language(lang)

    def _set_date_format(self):
        selected = self.date_format_box.get_value()
        date_format = [date_f[0] for date_f in _DATE_FORMATS if date_f[1] == selected][0]
        self.service.set_date_format(date_format)