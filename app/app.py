from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QMainWindow,
    QMenu,
    QScrollArea,
    QSizePolicy,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
    QWidgetAction,
)

from app.config import APP_NAME, WINDOW_HEIGHT, WINDOW_WIDTH
from app.core import AppState, CollapsibleSidebar, PushButton, center_window
from app.core.localization import Retranslatable
from app.database.connection import Database
from app.database.repositories import (
    CategoryRepo,
    RecurringTransactionRepo,
    TransactionRepo,
    UserProfileRepo,
    UserRepo,
    WalletRepo,
)
from app.features import (
    AnalysisService,
    AnalysisView,
    AuthService,
    AuthView,
    CategoriesView,
    CategoryService,
    DashboardService,
    DashboardView,
    DueTransactionDialog,
    HelpContactDialog,
    HistoryService,
    HistoryView,
    ImporterService,
    InvestmentView,
    ProfileService,
    ProfileView,
    SavingsView,
    SettingsService,
    SettingsView,
    TransactionService,
    TransactionView,
    UpcomingService,
    UpcomingView,
    WalletService,
    WalletsView,
    WelcomeDialog,
)


class MainWindow(Retranslatable, QMainWindow):
    def __init__(
        self, database: Database, app_state: AppState, settings_service: SettingsService
    ):
        super().__init__()

        self.database = database
        self.app_state = app_state
        self.settings_service = settings_service

        self._due_check_done = False

        self._init_services()
        self._init_ui()
        self._init_user_menu()
        self.retranslate_ui()

    def _init_services(self):
        """Create repos and services — single source of wiring."""
        # Repos
        self.user_repo = UserRepo(self.database)
        self.profile_repo = UserProfileRepo(self.database)
        self.wallet_repo = WalletRepo(self.database)
        self.category_repo = CategoryRepo(self.database)
        self.transaction_repo = TransactionRepo(self.database)
        self.recurring_repo = RecurringTransactionRepo(self.database)

        # Services
        self.auth_service = AuthService(
            user_repo=self.user_repo,
            profile_repo=self.profile_repo,
            wallet_repo=self.wallet_repo,
            category_repo=self.category_repo,
            settings_service=self.settings_service,
            app_state=self.app_state,
        )
        self.transaction_service = TransactionService(
            wallet_repo=self.wallet_repo,
            category_repo=self.category_repo,
            transaction_repo=self.transaction_repo,
            recurring_transaction_repo=self.recurring_repo,
            app_state=self.app_state,
        )
        self.category_service = CategoryService(
            wallet_repo=self.wallet_repo,
            category_repo=self.category_repo,
            transaction_repo=self.transaction_repo,
            recurring_transaction_repo=self.recurring_repo,
            app_state=self.app_state,
        )
        self.history_service = HistoryService(
            transaction_repo=self.transaction_repo, app_state=self.app_state
        )
        self.upcoming_service = UpcomingService(
            recurring_transaction_repo=self.recurring_repo,
            transaction_repo=self.transaction_repo,
            app_state=self.app_state,
        )
        self.wallet_service = WalletService(
            wallet_repo=self.wallet_repo,
            category_repo=self.category_repo,
            transaction_repo=self.transaction_repo,
            recurring_transaction_repo=self.recurring_repo,
            app_state=self.app_state,
        )
        self.analysis_service = AnalysisService(
            wallet_repo=self.wallet_repo,
            transaction_repo=self.transaction_repo,
            recurring_transaction_repo=self.recurring_repo,
            app_state=self.app_state,
        )
        self.dashboard_service = DashboardService(
            wallet_repo=self.wallet_repo,
            transaction_repo=self.transaction_repo,
            recurring_transaction_repo=self.recurring_repo,
            upcoming_service=self.upcoming_service,
            transaction_service=self.transaction_service,
            user_repo=self.user_repo,
            app_state=self.app_state,
        )
        self.importer_service = ImporterService(
            wallet_repo=self.wallet_repo,
            category_repo=self.category_repo,
            transaction_repo=self.transaction_repo,
            app_state=self.app_state,
        )
        self.profile_service = ProfileService(
            user_repo=self.user_repo,
            user_profile_repo=self.profile_repo,
            app_state=self.app_state,
        )

        # Connect app state
        self.app_state.user_changed.connect(self.log_in)
        self.app_state.user_changed.connect(self._update_user_chip)
        self.app_state.wallet_changed.connect(self._update_user_chip)
        self.app_state.wallet_changed.connect(self._check_due_transactions)

    def _init_ui(self):
        """
        Initializes main window
        Window is displayed after sign in or user login (any user data exisits)
        """
        self.setWindowTitle(APP_NAME)
        center_window(self, WINDOW_WIDTH, WINDOW_HEIGHT)

        # Top - level widget stack
        self.root_widget = QStackedWidget()
        self.setCentralWidget(self.root_widget)

        # Login view
        self.login_widget = AuthView(service=self.auth_service, app_state=self.app_state)
        self.root_widget.addWidget(self.login_widget)

        # Main content widget of the app
        self.main_widget = QWidget()
        main_layout = QHBoxLayout(self.main_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # Sidebar - collapsible (220 px <-> 72 px icon rail)
        self.sidebar = CollapsibleSidebar(self.main_widget)
        self.sidebar.page_selected.connect(self.set_current_section)
        self.sidebar.add_transaction_clicked.connect(self.add_transaction)
        self.sidebar.user_clicked.connect(self.show_dropdown_menu)
        self.sidebar.help_clicked.connect(self.show_help_contact)
        self.sidebar.set_page_visible(4, False)  # Savings - not ready yet
        self.sidebar.set_page_visible(5, False)  # Investment - not ready yet
        self.sidebar.set_collapsed(
            self.settings_service.get_sidebar_collapsed(), animate=False
        )
        self.sidebar.collapsed_changed.connect(
            self.settings_service.set_sidebar_collapsed
        )

        # User chip - opens the user menu
        self.user_box_btn = self.sidebar.user_chip

        # Scroll Area dla widżetu
        self.scroll_area = QScrollArea(self)
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setFrameShape(QFrame.NoFrame)

        # Główny layout contentu
        self.content = QWidget()
        self.content.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        self.content_layout = QVBoxLayout(self.content)
        self.content_layout.setContentsMargins(0, 0, 0, 0)
        self.content_layout.setSpacing(8)

        # Creating app sections
        self.dashboard_section = DashboardView(
            service=self.dashboard_service, app_state=self.app_state
        )
        self.dashboard_section.review_recent_signal.connect(
            lambda: self.set_current_section(2)
        )
        self.dashboard_section.review_upcoming_signal.connect(
            lambda: self.set_current_section(3)
        )
        self.history_section = HistoryView(
            service=self.history_service,
            transaction_service=self.transaction_service,
            settings_service=self.settings_service,
            importer_service=self.importer_service,
            app_state=self.app_state,
        )
        self.upcoming_section = UpcomingView(
            service=self.upcoming_service,
            transaction_service=self.transaction_service,
            settings_service=self.settings_service,
            app_state=self.app_state,
        )
        self.savings_section = SavingsView()
        self.investment_section = InvestmentView()
        self.categories_section = CategoriesView(
            service=self.category_service, app_state=self.app_state, parent=self
        )
        self.wallets_window = WalletsView(
            service=self.wallet_service, app_state=self.app_state, parent=self
        )
        self.settings_window = SettingsView(
            service=self.settings_service,
            app_state=self.app_state,
            user_name_provider=self._active_user_name,
            parent=self,
        )
        self.profile_window = ProfileView(
            profile_service=self.profile_service, app_state=self.app_state, parent=self
        )
        self.profile_window.user_deleted.connect(self.log_out)
        self.analysis_section = AnalysisView(
            service=self.analysis_service,
            wallet_service=self.wallet_service,
            app_state=self.app_state,
            parent=self,
        )

        # Stacked widgest for sections
        self.stacked_pages = QStackedWidget()
        self.stacked_pages.addWidget(self.dashboard_section)
        self.stacked_pages.addWidget(self.analysis_section)
        self.stacked_pages.addWidget(self.history_section)
        self.stacked_pages.addWidget(self.upcoming_section)
        self.stacked_pages.addWidget(self.savings_section)
        self.stacked_pages.addWidget(self.investment_section)
        self.stacked_pages.addWidget(self.categories_section)

        self.content_layout.addWidget(self.stacked_pages)
        self.scroll_area.setWidget(self.content)

        main_layout.addWidget(self.sidebar)
        main_layout.addWidget(self.scroll_area)

        self.root_widget.addWidget(self.main_widget)

        # Check for auto login
        self.auth_service.check_auto_login()

    def set_current_section(self, section_number: int = 0) -> None:
        self.stacked_pages.setCurrentIndex(section_number)
        # Keep the sidebar pill in sync (also for "View all" links)
        self.sidebar.set_current(section_number)

    def _update_user_chip(self, *_):
        """Show the active user's name and wallet in the sidebar chip."""
        user_id = self.app_state.active_user_id
        wallet_id = self.app_state.active_wallet_id
        if user_id is None:
            self.sidebar.set_user(None, None)
            return
        user_name = self.dashboard_service.get_user_name(user_id=user_id)
        wallet = (
            self.dashboard_service.get_wallet(wallet_id=wallet_id)
            if wallet_id is not None
            else None
        )
        self.sidebar.set_user(user_name, wallet.name if wallet else None)

    def _active_user_name(self) -> str:
        """Return the active user's name, or an empty string when logged out."""
        user_id = self.app_state.active_user_id
        if user_id is None:
            return ""
        return self.dashboard_service.get_user_name(user_id=user_id) or ""

    def _init_user_menu(self):
        """
        Creation of user menu which is dropdown box with:
            - Account settings
            - App settings
        """
        self.user_menu = QMenu(self)
        self.user_menu.setObjectName("DropDownMenu")

        # Widget for holding buttons
        menu_widget = QWidget(self)
        layout = QVBoxLayout(menu_widget)

        # Account settings buttons
        self.profile_btn = PushButton(
            height=30,
            width=125,
            object_name="neutralButton",
            on_click=lambda: self.profile_window.show(),
        )

        # App settings button
        self.app_settings_btn = PushButton(
            height=30,
            width=125,
            object_name="neutralButton",
            on_click=lambda: self.settings_window.show(),
        )

        # Wallets button
        self.wallet_btn = PushButton(
            height=30,
            width=125,
            object_name="neutralButton",
            on_click=lambda: self.wallets_window.show(),
        )

        # Wallets button
        self.logout_btn = PushButton(
            height=30,
            width=125,
            object_name="neutralButton",
            on_click=self.log_out,
        )

        # Add buttons to the layout
        layout.addWidget(self.profile_btn)
        layout.addWidget(self.wallet_btn)
        layout.addWidget(self.app_settings_btn)
        layout.addWidget(self.logout_btn)

        # Create a QWidgetAction to add custom widgets to the QMenu
        widget_action = QWidgetAction(self)
        widget_action.setDefaultWidget(menu_widget)

        # Add the QWidgetAction to the dropdown menu
        self.user_menu.addAction(widget_action)

    def retranslate_ui(self) -> None:
        """Set the user menu texts in the active language."""
        self.profile_btn.setText(self.tr("Profile"))
        self.app_settings_btn.setText(self.tr("App Settings"))
        self.wallet_btn.setText(self.tr("Wallets"))
        self.logout_btn.setText(self.tr("Log out"))

    def show_dropdown_menu(self):
        """
        Method to show dropdown user menu
        """
        # Show the dropdown menu under the main button
        self.user_menu.exec(
            self.user_box_btn.mapToGlobal(self.user_box_btn.rect().bottomLeft())
        )

    def add_transaction(self):
        dialog = TransactionView(parent=self, service=self.transaction_service)

        dialog.show()

    def log_in(self):
        if self.app_state.active_user_id is None:
            return
        if self.root_widget.currentIndex() == 1:
            return

        self.root_widget.setCurrentIndex(1)
        self.set_current_section(self.settings_service.get_default_page())

    def log_out(self):
        """
        Method used for showing window with user wallets.
        """
        self.settings_service.clear_last_user_id()

        self.user_menu.hide()
        self._due_check_done = False
        self.app_state.set_active_user(None)
        self.app_state.set_active_wallet(None)
        self.root_widget.setCurrentIndex(0)

    def _check_due_transactions(self, wallet_id: int):
        """Check due transaction and show dialog"""
        if self._due_check_done:
            return

        if wallet_id is None:
            return

        self._due_check_done = True
        self._show_welcome_once()
        if self.upcoming_service.get_due_count(wallet_id) > 0:
            dialog = DueTransactionDialog(
                service=self.upcoming_service,
                transaction_service=self.transaction_service,
                parent=self,
            )
            dialog.exec()

    def show_help_contact(self):
        """Open the Help & contact dialog; it can reopen the welcome tour."""
        dialog = HelpContactDialog(parent=self)
        dialog.show_welcome_requested.connect(self.show_welcome_tour)
        dialog.exec()

    def show_welcome_tour(self):
        """Show the welcome tour on request, without touching the "seen" flag."""
        WelcomeDialog(
            user_name=self._active_user_name(),
            language=self.settings_service.get_language(),
            parent=self,
        ).exec()

    def _show_welcome_once(self):
        """Show the welcome tour once per user, before the due-transactions dialog.

        The tour counts as seen however it was closed (finished, skipped or closed).
        """
        user_id = self.app_state.active_user_id
        if user_id is None or self.settings_service.is_welcome_seen(user_id):
            return
        WelcomeDialog(
            user_name=self._active_user_name(),
            language=self.settings_service.get_language(),
            parent=self,
        ).exec()
        self.settings_service.set_welcome_seen(user_id)
