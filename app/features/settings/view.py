from PySide6.QtCore import QT_TRANSLATE_NOOP, QCoreApplication, Qt
from PySide6.QtWidgets import QDialog, QFrame, QLabel, QScrollArea, QVBoxLayout, QWidget

from app.core.app_state import AppState
from app.core.localization import Language, Retranslatable
from app.core.widgets.buttons import PushButton
from app.core.widgets.combo_box import ComboBox
from app.core.widgets.dialog_footer import DialogFooter
from app.core.widgets.line_frames import HLine
from app.core.widgets.toggle_switch import SwitchInput

from .service import SettingsService

_THEMES = [
    ["dark", QT_TRANSLATE_NOOP("SettingsView", "dark")],
    ["light", QT_TRANSLATE_NOOP("SettingsView", "light")],
]
_SECTIONS = [
    [0, QT_TRANSLATE_NOOP("SettingsView", "Dashboard")],
    [1, QT_TRANSLATE_NOOP("SettingsView", "Analysis")],
    [2, QT_TRANSLATE_NOOP("SettingsView", "History")],
    [3, QT_TRANSLATE_NOOP("SettingsView", "Upcoming")],
    [4, QT_TRANSLATE_NOOP("SettingsView", "Investment")],
    [5, QT_TRANSLATE_NOOP("SettingsView", "Upcoming")],
    [6, QT_TRANSLATE_NOOP("SettingsView", "Categories")],
]
_ROWS_PER_PAGE = [[50, "50"], [100, "100"], [150, "150"]]
# Native names - never translated
_LANGUAGES = [[language.value, language.native_name] for language in Language]
# Date patterns are formats, not text - never translated
_DATE_FORMATS = [["%d.%m.%Y", "DD.MM.YYYY"], ["%d-%m-%Y", "DD-MM-YYYY"]]


def _translated(items: list) -> list:
    """Translate the display text of (data, source text) pairs.

    Args:
        items (list): Pairs marked with QT_TRANSLATE_NOOP("SettingsView", ...).

    Returns:
        list: Pairs with the display text in the active language.
    """
    return [
        [data, QCoreApplication.translate("SettingsView", text)] for data, text in items
    ]


class SettingsView(Retranslatable, QDialog):
    def __init__(
        self,
        service: SettingsService,
        app_state: AppState,
        user_name_provider=None,
        parent=None,
    ):
        """Application settings dialog.

        Args:
            service (SettingsService): Persists the settings.
            app_state (AppState): Shared application state.
            user_name_provider (callable, optional): Returns the active user's name for the welcome tour.
            parent (QWidget, optional): Parent widget.
        """
        super().__init__(parent)

        # here place variables used in class
        self.service = service
        self.app_state = app_state
        self.user_name_provider = (
            user_name_provider  # active user's name for the welcome tour
        )

        self._init_view()

    def _init_view(self):
        """Build the header, the settings sections and the footer."""
        self.setFixedSize(450, 600)
        self.setObjectName("settingsDialog")

        self.title_label = QLabel(self)
        self.title_label.setObjectName("settingsDialogTitle")
        self.title_label.setAlignment(Qt.AlignmentFlag.AlignLeft)

        self.subtitle_label = QLabel(self)
        self.subtitle_label.setObjectName("settingsDialogSubtitle")
        self.subtitle_label.setAlignment(Qt.AlignmentFlag.AlignLeft)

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
        self.appearance_label = QLabel()
        self.appearance_label.setObjectName("settingsSectionLabel")

        self.theme_box = ComboBox(
            values=_translated(_THEMES), on_change=self._set_theme
        )
        self.theme_box.combo_box.blockSignals(True)
        self.theme_box.set_data(self.service.get_theme())
        self.theme_box.combo_box.blockSignals(False)

        # Startup
        self.startup_label = QLabel()
        self.startup_label.setObjectName("settingsSectionLabel")

        self.remeber_last_user_input = SwitchInput(
            default_value=self.service.get_remember_last_user(),
            on_change=self.service.set_remember_last_user,
        )
        self.remeber_last_user_input.label.setObjectName("formSectionLabel")
        self.startup_box = ComboBox(
            values=_translated(_SECTIONS),
        )
        # select before connecting, so the initial selection is not written back
        self.startup_box.combo_box.setCurrentIndex(
            self._section_index(self.service.get_default_page())
        )
        self.startup_box.combo_box.currentIndexChanged.connect(
            self.service.set_default_page
        )

        # Data
        self.data_label = QLabel()
        self.data_label.setObjectName("settingsSectionLabel")

        self.rows_page_box = ComboBox(
            values=_ROWS_PER_PAGE,
            default_value=str(self.service.get_page_size()),
            on_change=self._set_page_size,
        )
        # helper text sits under the box
        self.rows_page_box.widget_layout.removeWidget(self.rows_page_box.sub_label)
        self.rows_page_box.widget_layout.addWidget(self.rows_page_box.sub_label)

        # Regional
        self.regional_label = QLabel()
        self.regional_label.setObjectName("settingsSectionLabel")

        self.language_box = ComboBox(
            values=_LANGUAGES,
        )
        self.language_box.set_data(
            Language.from_code(self.service.get_language()).value
        )
        self.language_box.combo_box.currentIndexChanged.connect(self._set_language)

        self.date_format_box = ComboBox(
            values=_DATE_FORMATS, on_change=self._set_date_format
        )
        self.date_format_box.combo_box.blockSignals(True)
        self.date_format_box.set_data(self.service.get_date_format())
        self.date_format_box.combo_box.blockSignals(False)

        # Help

        # Sections: overline, fields; a rule *between* sections
        sections = [
            (self.appearance_label, [self.theme_box]),
            (self.startup_label, [self.remeber_last_user_input, self.startup_box]),
            (self.data_label, [self.rows_page_box]),
            (self.regional_label, [self.language_box, self.date_format_box]),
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

        self.close_btn = PushButton(
            width=100, alternate_look=True, on_click=lambda: self.close()
        )

        header = QWidget(self)
        header_layout = QVBoxLayout(header)
        header_layout.setSpacing(4)
        header_layout.setContentsMargins(24, 24, 24, 8)
        header_layout.addWidget(self.title_label)
        header_layout.addWidget(self.subtitle_label)

        # Main layout
        main_layout = QVBoxLayout(self)
        main_layout.setSpacing(0)
        main_layout.setContentsMargins(0, 0, 0, 0)

        # Add widgets
        main_layout.addWidget(header)
        main_layout.addWidget(scroll_area)
        main_layout.addWidget(DialogFooter(self.close_btn, parent=self))

        self.retranslate_ui()

    # ui manipulations
    def retranslate_ui(self) -> None:
        """Set every text of the dialog in the active language."""
        self.title_label.setText(self.tr("Settings"))
        self.subtitle_label.setText(self.tr("Preferences for the application"))

        self.appearance_label.setText(self.tr("APPEARANCE"))
        self.theme_box.set_label(self.tr("Theme"))
        self.theme_box.set_item_texts([text for _, text in _translated(_THEMES)])

        self.startup_label.setText(self.tr("STARTUP"))
        self.remeber_last_user_input.set_label(
            self.tr("Remember last user"),
            self.tr("Skip the profile picker next launch"),
        )
        self.startup_box.set_label(self.tr("Open on"))
        self.startup_box.set_item_texts([text for _, text in _translated(_SECTIONS)])

        self.data_label.setText(self.tr("DATA"))
        self.rows_page_box.set_label(self.tr("Rows per page"))
        self.rows_page_box.set_sub_text(self.tr("History and Upcoming tables"))

        self.regional_label.setText(self.tr("REGIONAL"))
        self.language_box.set_label(self.tr("Language"))
        self.date_format_box.set_label(self.tr("Date format"))

        self.close_btn.setText(self.tr("Close"))

    # helpers
    def _section_index(self, section_num: int) -> int:
        """Return the combo index of a start page.

        Args:
            section_num (int): Page index stored in settings.

        Returns:
            int: Combo index, 0 when unknown.
        """
        for index, (section, _) in enumerate(_SECTIONS):
            if section == section_num:
                return index
        return 0

    # Setters
    def _set_theme(self):
        """Store the selected theme."""
        self.service.set_theme(self.theme_box.get_data())

    def _set_page_size(self, idx):
        """Store the selected page size.

        Args:
            idx (int): Combo index.
        """
        self.service.set_page_size(_ROWS_PER_PAGE[idx][0])

    def _set_language(self):
        """Store the selected language; the app switches to it live."""
        self.service.set_language(self.language_box.get_data())

    def _set_date_format(self):
        """Store the selected date format."""
        self.service.set_date_format(self.date_format_box.get_data())
