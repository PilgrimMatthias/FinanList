from PySide6.QtCore import QCoreApplication
from app.core import AppState
from app.database.repositories import (
    UserRepo,
    UserProfileRepo,
    WalletRepo,
    CategoryRepo,
)
from app.database import User, UserProfile, Wallet, Category
from app.features.settings.service import SettingsService
from app.core.enums import Currency, OperationType
from app.core.constants import (
    DEFAULT_INCOME_CATEGORY,
    DEFAULT_MAIN_CATEGORIES,
    DEFAULT_SUB_CATEGORIES,
    DEFAULT_WALLET_NAME,
    default_name,
)
from app.core.exceptions import ValidationError


class AuthService:
    def __init__(
        self,
        user_repo: UserRepo,
        profile_repo: UserProfileRepo,
        wallet_repo: WalletRepo,
        category_repo: CategoryRepo,
        settings_service: SettingsService,
        app_state: AppState,
    ):
        super().__init__()

        self.user_repo = user_repo
        self.profile_repo = profile_repo
        self.wallet_repo = wallet_repo
        self.category_repo = category_repo
        self.settings_service = settings_service
        self.app_state = app_state

    def get_all_users(self) -> list[User]:
        """Method to get all users from database"""
        return self.user_repo.get_all()

    def create_user(
        self,
        name: str,
        gross_salary_monthly: float = 0,
        net_salary_monthly: float = 0,
        everyday_spending_monthly: float = 0,
        initial_balance: float = 0,
        currency: Currency = Currency.PLN,
    ):
        """Create new user with it's own profile and first wallet"""

        # Validation
        if gross_salary_monthly < 0:
            raise ValidationError(QCoreApplication.translate("AuthService", "Gross salary (monthly) must equel or higher than 0"))
        if net_salary_monthly < 0:
            raise ValidationError(QCoreApplication.translate("AuthService", "Net salary (monthly) must equel or higher than 0"))
        if everyday_spending_monthly < 0:
            raise ValidationError(
                QCoreApplication.translate("AuthService", "Estimated expenses (monthly) must equel or higher than 0")
            )
        if initial_balance < 0:
            raise ValidationError(QCoreApplication.translate("AuthService", "Inittial balance must equel or higher than 0"))

        with self.user_repo.db.transaction():
            # Create new user
            new_user = User(name=name)
            new_user = self.user_repo.create_no_commit(user=new_user)

            # Create new user profile
            new_user_profile = UserProfile(user_id=new_user.id, currency=currency)
            self.profile_repo.create_no_commit(profile=new_user_profile)

            # Create first wallet
            new_wallet = Wallet(
                user_id=new_user.id,
                name=default_name(DEFAULT_WALLET_NAME),
                currency=currency,
                initial_balance=initial_balance,
                net_salary_monthly=net_salary_monthly,
                everyday_spending_monthly=everyday_spending_monthly,
            )
            new_wallet = self.wallet_repo.create_no_commit(wallet=new_wallet)

            for main_category in DEFAULT_MAIN_CATEGORIES:
                temp_main_category = Category(
                    wallet_id=new_wallet.id,
                    name=default_name(main_category),
                    operation_type=OperationType.EXPENSE,
                )
                temp_main_category = self.category_repo.create_no_commit(
                    temp_main_category
                )

                for sub_category in DEFAULT_SUB_CATEGORIES:
                    temp_sub_category = Category(
                        wallet_id=new_wallet.id,
                        name=default_name(sub_category),
                        operation_type=OperationType.EXPENSE,
                        parent_id=temp_main_category.id,
                    )
                    temp_sub_category = self.category_repo.create_no_commit(
                        temp_sub_category
                    )

                if main_category == "Private":
                    temp_sub_category = Category(
                        wallet_id=new_wallet.id,
                        name=default_name(DEFAULT_INCOME_CATEGORY),
                        operation_type=OperationType.INCOME,
                        parent_id=temp_main_category.id,
                    )
                    temp_sub_category = self.category_repo.create_no_commit(
                        temp_sub_category
                    )

            # Uncathegorized category
            temp_sub_category = Category(
                wallet_id=new_wallet.id,
                name="Uncategorized",
                operation_type=OperationType.EXPENSE,
                is_protected=True,
            )
            temp_sub_category = self.category_repo.create_no_commit(temp_sub_category)

        # Update state
        self.app_state.set_active_user(user_id=new_user.id)
        self.app_state.set_active_wallet(wallet_id=new_wallet.id)

    def select_user(self, user_id: int):
        """Select currently active user"""
        self.app_state.set_active_user(user_id=user_id)

        wallets = self.wallet_repo.get_by_user_id(user_id)
        if wallets:
            self.app_state.set_active_wallet(wallet_id=wallets[0].id)

        if self.settings_service.get_remember_last_user():
            self.settings_service.set_last_user_id(id=user_id)

    def check_auto_login(self):
        """Check if user is single and/or has auto login -> if yes user is automatically logged in"""
        if not self.settings_service.get_remember_last_user():
            return
        user_id = self.settings_service.get_last_user_id()
        if user_id is None:
            return

        user = self.user_repo.get_user_by_id(id=user_id)
        if user is None:
            self.settings_service.clear_last_user_id()
            return

        self.select_user(user_id=user.id)
