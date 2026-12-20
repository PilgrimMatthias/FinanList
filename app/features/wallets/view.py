from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QFrame,
    QLabel,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from app.config import WALLET_WINDOW_HEIGHT, WALLET_WINDOW_WIDTH
from app.core import HLine, show_confirmation, show_error
from app.core.app_state import AppState
from app.core.exceptions import ValidationError
from app.core.widgets.buttons import PushButton
from app.database.models import Wallet

from .service import WalletService
from .widgets.wallet_card import WalletCard
from .widgets.wallet_form_dialog import WalletFormDialog
from app.core.localization import Retranslatable


class WalletsView(Retranslatable, QDialog):
    """# Wallets view

    Displayes all wallets for current user and add button which give option to create new wallet.
    """

    def __init__(self, service: WalletService, app_state: AppState, parent=None):
        super().__init__(parent=parent)

        self.service = service
        self.app_state = app_state

        self._wallet_cards = []

        self._init_view()

        self.app_state.wallet_changed.connect(self._reload)

    def _init_view(self):
        """Initialize view"""
        self.setFixedWidth(WALLET_WINDOW_WIDTH)
        self.setFixedHeight(WALLET_WINDOW_HEIGHT)

        self.title_label = QLabel(self)
        self.title_label.setObjectName("transactionLabel")
        self.title_label.setAlignment(Qt.AlignmentFlag.AlignLeft)

        # Wallet cards
        self.scroll_area = QScrollArea(self)
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setFrameShape(QFrame.NoFrame)

        wallet_cards_widget = QWidget(self)

        self.scroll_area.setWidget(wallet_cards_widget)

        self.wallet_cards_layout = QVBoxLayout(wallet_cards_widget)
        self.wallet_cards_layout.setSpacing(16)
        self.wallet_cards_layout.setContentsMargins(24, 0, 24, 16)

        # Header: layout margins (QSS padding on the label would override contentsMargins)
        header = QWidget(self)
        header_layout = QVBoxLayout(header)
        header_layout.setContentsMargins(24, 24, 24, 8)
        header_layout.setSpacing(0)
        header_layout.addWidget(self.title_label)

        # Main layout
        main_layout = QVBoxLayout(self)
        main_layout.setSpacing(8)
        main_layout.setContentsMargins(0, 0, 0, 0)

        self.add_btn = PushButton(
            height=52,
            width=WALLET_WINDOW_WIDTH - 48,
            object_name="addWalletBtn",
            on_click=lambda: self._show_wallet_dialog(wallet=None),
        )

        # Footer: rule + dashed add button
        footer = QWidget(self)
        footer_layout = QVBoxLayout(footer)
        footer_layout.setContentsMargins(0, 0, 0, 0)
        footer_layout.setSpacing(16)
        footer_layout.addWidget(HLine())
        footer_layout.addWidget(self.add_btn, alignment=Qt.AlignmentFlag.AlignCenter)
        footer_layout.addSpacing(8)

        # Add widgets
        main_layout.addWidget(header)
        main_layout.addWidget(self.scroll_area)
        main_layout.addWidget(footer)

        self.retranslate_ui()

    def retranslate_ui(self) -> None:
        """Set the window texts in the active language."""
        self.title_label.setText(self.tr("Wallets"))
        self.add_btn.setText(self.tr("+ Add wallet"))

    # Reloading views
    def _reload(self, wallet_id: int = None):
        """Reload view method

        Clears current layout and then creates all the cards for user walets.
        """
        self._clear()  # clear view
        self._wallet_cards = []

        # Get user wallets
        user_wallets = self.service.get_all_wallets(
            user_id=self.app_state.active_user_id
        )

        # Create cards
        for wallet in user_wallets:
            temp_card = WalletCard(
                wallet=wallet,
                is_active=wallet.id == self.app_state.active_wallet_id,
                balance=self.service.get_balance(wallet_id=wallet.id),
                is_only_wallet=len(user_wallets) == 1,
            )

            temp_card.edit_requested.connect(self._show_wallet_dialog)
            temp_card.delete_requested.connect(self._on_delete_wallet)
            temp_card.set_active_requested.connect(self._set_wallet_as_active)

            self._wallet_cards.append(temp_card)
            self.wallet_cards_layout.addWidget(temp_card)
        self.wallet_cards_layout.addStretch()

    def _clear(self):
        """Remove all wallet cards from the layout."""
        while self.wallet_cards_layout.count():
            item = self.wallet_cards_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()

    def showEvent(self, event):
        super().showEvent(event)
        self._reload()

    # Wallet operations
    def _show_wallet_dialog(self, wallet: Wallet = None):
        """Show wallet dialog for create/edit"""
        wallet_dialog = WalletFormDialog(
            service=self.service, wallet=wallet, parent=self
        )
        wallet_dialog.show()

    def _set_wallet_as_active(self, wallet: Wallet):
        """Set wallet as active"""
        if wallet:
            self.service.set_active_wallet(wallet_id=wallet.id)

    def _on_delete_wallet(self, wallet: Wallet):
        """On delete method for deletion of wallet"""
        if wallet.id == self.app_state.active_wallet_id:
            show_error(
                self, self.tr("Cannot delete the active wallet. Switch to another wallet first.")
            )
            return

        impact = self.service.get_delete_impact(wallet.id)
        message = (
            self.tr('This will permanently delete "{0}" and all its data:').format(wallet.name)
            + "\n\n• "
            + self.tr("%n transaction(s)", "", impact["transactions"])
            + "\n• "
            + self.tr("%n recurring transaction(s)", "", impact["recurring"])
            + "\n• "
            + self.tr("%n category(ies)", "", impact["categories"])
            + "\n\n"
            + self.tr("This action cannot be undone.")
        )

        if show_confirmation(
            self, message, title=self.tr("Delete wallet"), confirm_text=self.tr("Delete wallet")
        ):
            try:
                self.service.delete_wallet(wallet.id)
            except ValidationError as e:
                show_error(self, str(e))
