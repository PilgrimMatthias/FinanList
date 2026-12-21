from PySide6.QtGui import QPixmap, Qt
from PySide6.QtWidgets import (
    QWidget,
    QLabel,
    QVBoxLayout,
    QHBoxLayout,
    QSizePolicy,
    QStackedWidget,
    QGridLayout,
    QSpacerItem,
)
from app.core import (
    Frame,
    TextInput,
    PushButton,
    ComboBox,
    UserProfileWidget,
    show_error,
)
from app.core.enums import Currency
from app.core.localization import Retranslatable, Language
from app.core.theme.palette import Palette, palette_signals
from .service import AuthService
from app.core.app_state import AppState
from app.config import APP_NAME, LOGIN_LOGO_DARK, LOGIN_LOGO_LIGHT

from app.core.exceptions import ValidationError, AppError

LOGO_HEIGHT = 56
# Native names - never translated
_LANGUAGES = [[language.value, language.native_name] for language in Language]


class AuthView(Retranslatable, QWidget):
    def __init__(self, service: AuthService, app_state: AppState):
        super().__init__()

        # here place variables used in class
        self.service = service
        self.app_state = app_state
        self.new_user_widget = None

        self._init_view()

        self._refresh_logo()
        palette_signals.changed.connect(self._on_theme_changed)
        self.app_state.language_changed.connect(self._set_combo_language)

    def _init_view(self):
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        self.setMinimumWidth(0)

        # Logo
        logo_frame = Frame(self, add_stylesheet=False)

        self.logo_layout = QHBoxLayout(logo_frame)
        self.logo_layout.setSpacing(6)
        self.logo_layout.setContentsMargins(0, 24, 0, 24)

        logo_widget = QWidget()
        logo_layout_inside = QVBoxLayout(logo_widget)
        logo_layout_inside.setSpacing(6)
        logo_layout_inside.setContentsMargins(120, 0, 0, 0)

        self.logo_label = QLabel(self)
        self.logo_label.setObjectName("logoLabel")
        self.logo_label.setAccessibleName(APP_NAME)
        self.logo_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.subtitle_label = QLabel(self)
        self.subtitle_label.setObjectName("loginSubtitle")
        self.subtitle_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        logo_layout_inside.addWidget(self.logo_label)
        logo_layout_inside.addWidget(self.subtitle_label)

        lang_switcher_widget = QWidget(self)
        self.lang_switcher_layout = QVBoxLayout(lang_switcher_widget)
        self.lang_switcher_layout.setContentsMargins(0, 0, 0, 0)
        self.language_box = ComboBox(
            values=_LANGUAGES,
        )
        self.language_box.setFixedWidth(100)
        self.language_box.set_data(
            Language.from_code(self.service.settings_service.get_language()).value
        )
        self.language_box.combo_box.currentIndexChanged.connect(self._set_language)

        self.lang_switcher_layout.addWidget(self.language_box, alignment=Qt.AlignmentFlag.AlignTop  )

        # self.logo_layout.addWidget(self.logo_label)
        # self.logo_layout.addWidget(self.subtitle_label)
        self.logo_layout.addWidget(logo_widget, stretch=2 )
        self.logo_layout.addWidget(lang_switcher_widget)

        user_list_frame = self._create_user_list_widget()

        sign_up_frame = self._create_sign_up_widget()

        self.stack_widget = QStackedWidget(self)
        self.stack_widget.addWidget(user_list_frame)
        self.stack_widget.addWidget(sign_up_frame)

        self.stack_widget.setCurrentIndex(0)
        # subtitle only belongs to the picker page
        self.stack_widget.currentChanged.connect(
            lambda idx: self.subtitle_label.setVisible(idx == 0)
        )

        # Main layout
        main_layout = QVBoxLayout(self)
        self.setLayout(main_layout)
        main_layout.setSpacing(16)
        main_layout.setContentsMargins(24, 24, 24, 24)

        # Add widgets
        main_layout.addWidget(logo_frame)
        main_layout.addStretch(1)
        main_layout.addWidget(self.stack_widget, alignment=Qt.AlignmentFlag.AlignCenter)
        main_layout.addStretch(2)

        # Set alignment of widget
        main_layout.setAlignment(Qt.AlignmentFlag.AlignVCenter)

        self.retranslate_ui()

    # ui manipulations
    def retranslate_ui(self) -> None:
        """Set every text of the view in the active language."""
        self.subtitle_label.setText(self.tr("Who’s tracking today?"))
        if self.new_user_widget is not None:
            self.new_user_widget.set_username(self.tr("Create user"))

        self.name_input.set_label(self.tr("Name"))
        self.name_input.set_placeholder(self.tr("Enter your name"))
        self.gross_salary_input.set_label(self.tr("Gross salary (monthly)"))
        self.gross_salary_input.set_placeholder(self.tr("Enter your monthly gross salary"))
        self.net_salary_input.set_label(self.tr("Net salary (monthly)"))
        self.net_salary_input.set_placeholder(self.tr("Enter your monthly net salary"))
        self.avg_expenses_input.set_label(self.tr("Everyday spending"))
        self.avg_expenses_input.set_placeholder(self.tr("Enter your everyday spendings (monthly)"))
        self.avg_expenses_input.set_helper_text(self.tr("* Monthly, excluding scheduled bills and transfers"))
        self.initial_balance_input.set_label(self.tr("Current account balance"))
        self.initial_balance_input.set_placeholder(self.tr("Enter your current account balance"))
        self.currency_input.set_label(self.tr("Currency"))
        self.currency_input.set_placeholder(self.tr("Choose your preffered currency"))
        self.language_box.set_label(self.tr("Language"))

        self.signup_btn.setText(self.tr("Sign up"))
        self.cancel_btn.setText(self.tr("Cancel"))

    def _refresh_logo(self) -> None:
        """Show the logo (icon + name) drawn for the current theme."""
        file = LOGIN_LOGO_DARK if Palette.theme() == "dark" else LOGIN_LOGO_LIGHT
        pixmap = QPixmap(str(file))
        if pixmap.isNull():
            self.logo_label.setText(APP_NAME)
            return
        ratio = self.devicePixelRatioF()
        pixmap = pixmap.scaledToHeight(
            round(LOGO_HEIGHT * ratio), Qt.TransformationMode.SmoothTransformation
        )
        pixmap.setDevicePixelRatio(ratio)
        self.logo_label.setPixmap(pixmap)

    def _on_theme_changed(self, _theme: str) -> None:
        """Swap the logo after a theme switch.

        Args:
            _theme (str): New theme name (unused).
        """
        self._refresh_logo()

    def _create_user_list_widget(self) -> Frame:
        """Create user list widget"""
        user_list_frame = Frame(self, add_stylesheet=False)

        user_list_layout = QGridLayout(user_list_frame)
        user_list_layout.setHorizontalSpacing(48)
        user_list_layout.setVerticalSpacing(32)

        col_counter = 0
        row_counter = 0
        users = self.service.get_all_users()
        for user in users:

            temp_user_widget = UserProfileWidget(
                self,
                initial=user.name[0],
                username=user.name,
                on_click=lambda _, uid=user.id: self.service.select_user(uid),
            )

            user_list_layout.addWidget(
                temp_user_widget,
                row_counter,
                col_counter,
                alignment=Qt.AlignmentFlag.AlignCenter,
            )

            col_counter += 1

            if col_counter == 3:
                col_counter = 0
                row_counter += 1

        user_list_layout.setColumnStretch(0, 0)

        if len(users) >= 2:
            user_list_layout.setColumnStretch(1, 0)

        if len(users) >= 3:
            user_list_layout.setColumnStretch(2, 0)

        new_user_widget = UserProfileWidget(
            self,
            initial="+",
            username=self.tr("Create user"),
            on_click=lambda: self.stack_widget.setCurrentIndex(1),
            add=True,
        )

        self.new_user_widget = new_user_widget
        user_list_layout.addWidget(
            new_user_widget,
            row_counter,
            col_counter + 1,
            alignment=Qt.AlignmentFlag.AlignCenter,
        )

        return user_list_frame

    def _create_sign_up_widget(self) -> Frame:
        """Create sign up widget box"""
        sign_up_widget = Frame(self)
        sign_up_widget.setObjectName("authCard")

        sign_up_layout = QVBoxLayout(sign_up_widget)
        sign_up_layout.setSpacing(4)
        sign_up_layout.setContentsMargins(24, 24, 24, 24)

        self.name_input = TextInput(self)
        self.gross_salary_input = TextInput(self, validate_number=True)
        self.net_salary_input = TextInput(self, validate_number=True)
        self.avg_expenses_input = TextInput(self, validate_number=True)
        self.initial_balance_input = TextInput(self, validate_number=True)
        self.currency_input = ComboBox(
            self,
            values=[
                (currency.value, "{0} · {1}".format(currency.name, currency.value))
                for currency in Currency
            ],
            default_value="{0} · {1}".format(Currency.PLN.name, Currency.PLN.value),
        )

        # Navigation frame and layout
        navigation_btn_frame = QWidget(self)
        self.navigation_layout = QHBoxLayout(navigation_btn_frame)

        self.signup_btn = PushButton(width=110, height=44, on_click=self._on_sign_up)
        self.cancel_btn = PushButton(
            width=110,
            height=44,
            object_name="dangerButton",
            on_click=self._on_cancel,
        )

        self.navigation_layout.addStretch()
        self.navigation_layout.addWidget(
            self.cancel_btn, alignment=Qt.AlignmentFlag.AlignRight
        )

        self.navigation_layout.addWidget(
            self.signup_btn,
        )
        self.navigation_layout.setContentsMargins(0, 16, 0, 0)
        self.navigation_layout.setSpacing(12)

        sign_up_layout.addWidget(self.name_input)
        sign_up_layout.addWidget(self.gross_salary_input)
        sign_up_layout.addWidget(self.net_salary_input)
        sign_up_layout.addWidget(self.avg_expenses_input)
        sign_up_layout.addWidget(self.initial_balance_input)
        sign_up_layout.addWidget(self.currency_input)
        sign_up_layout.addWidget(navigation_btn_frame)
        sign_up_layout.addStretch()

        return sign_up_widget

    def _on_sign_up(self):
        """
        On sign up manages validation of user inputs, creating user and refreshing UI.
        """
        msg = []

        # Validate inputs
        required_fields = {
            self.tr("name"): self.name_input,
            self.tr("gross salary"): self.gross_salary_input,
            self.tr("net salary"): self.net_salary_input,
            self.tr("average expenses"): self.avg_expenses_input,
            self.tr("initial balance"): self.initial_balance_input,
        }
        msg = [name for name, field in required_fields.items() if not field.is_filled()]

        # Display error box if sth must be filled
        if len(msg) > 0:
            self._show_error(self.tr("Please fill in: {0}").format(", ".join(msg)))
            return

        try:
            self.service.create_user(
                name=self.name_input.get_value(),
                gross_salary_monthly=self.gross_salary_input.get_value(),
                net_salary_monthly=self.net_salary_input.get_value(),
                everyday_spending_monthly=self.avg_expenses_input.get_value(),
                initial_balance=self.initial_balance_input.get_value(),
                currency=Currency(self.currency_input.get_data()),
            )

            self._clear_sign_up_form()
            self._refresh_user_list()
            self.stack_widget.setCurrentIndex(0)
        except ValidationError as e:
            self._show_error(str(e))
        except AppError as e:
            self._show_error(self.tr("Something went wrong: {0}").format(e))

    def _refresh_user_list(self):
        """Refresh user list widget with list of all users. Updates everytime user is created"""
        old_widget = self.stack_widget.widget(0)
        new_widget = self._create_user_list_widget()
        self.stack_widget.removeWidget(old_widget)
        old_widget.deleteLater()
        self.stack_widget.insertWidget(0, new_widget)

    def _clear_sign_up_form(self):
        """Clear sign up form after _on_signup"""
        self.name_input.clear()
        self.gross_salary_input.clear()
        self.net_salary_input.clear()
        self.avg_expenses_input.clear()
        self.initial_balance_input.clear()

    def _on_cancel(self):
        """Cancel form and return to user screen"""
        self._clear_sign_up_form()
        self.stack_widget.setCurrentIndex(0)

    def _show_error(self, msg: str):
        """Show error dialog"""
        show_error(self, message=msg)

    def showEvent(self, event):
        """Override showEvent - refreshes user list"""
        super().showEvent(event)
        self._refresh_logo()  # the screen's pixel ratio is known only now
        self._refresh_user_list()
        self.stack_widget.setCurrentIndex(0)

    def _set_language(self):
        """Store the selected language; the app switches to it live."""
        self.service.settings_service.set_language(self.language_box.get_data())

    def _set_combo_language(self):
        """Update language."""
        self.language_box.set_data(
            Language.from_code(self.service.settings_service.get_language()).value
        )
