from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QSizePolicy, QVBoxLayout

from app.core.theme.palette import Palette, palette_signals

QWIDGETSIZE_MAX = 16777215


class UserChip(QPushButton):
    """Sidebar user chip: avatar initial, user name, active wallet and an optional chevron.

    Clicking it opens the user menu (Profile / Wallets / App settings / Log out).
    Styled by QSS: QPushButton#userChip and its QLabel children.
    """

    AVATAR_SIZE = 36
    COMPACT_WIDTH = 44

    def __init__(self, parent=None, on_click=None, show_chevron: bool = True):
        super().__init__(parent)

        # here place variables used in class
        self._show_chevron = show_chevron
        self._compact = False

        self._init_view()

        palette_signals.changed.connect(lambda _theme: self._update_chevron())
        if on_click is not None:
            self.clicked.connect(on_click)

    def _init_view(self):
        """Build the avatar, name / wallet labels and chevron."""
        self.setObjectName("userChip")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedHeight(52)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

        self._layout = QHBoxLayout(self)
        self._layout.setContentsMargins(8, 6, 8, 6)
        self._layout.setSpacing(10)

        self.avatar = QLabel(self)
        self.avatar.setObjectName("userChipAvatar")
        self.avatar.setFixedSize(self.AVATAR_SIZE, self.AVATAR_SIZE)
        self.avatar.setAlignment(Qt.AlignmentFlag.AlignCenter)

        text_layout = QVBoxLayout()
        text_layout.setContentsMargins(0, 0, 0, 0)
        text_layout.setSpacing(0)
        self.name_label = QLabel(self)
        self.name_label.setObjectName("userChipName")
        self.wallet_label = QLabel(self)
        self.wallet_label.setObjectName("userChipWallet")
        text_layout.addWidget(self.name_label)
        text_layout.addWidget(self.wallet_label)

        self.chevron = QLabel(self)
        self.chevron.setFixedSize(14, 14)
        self.chevron.setVisible(self._show_chevron)

        for label in (self.avatar, self.name_label, self.wallet_label, self.chevron):
            # Clicks go to the button underneath
            label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

        self._layout.addWidget(self.avatar)
        self._layout.addLayout(text_layout, 1)
        self._layout.addWidget(self.chevron)

        self._update_chevron()

    # ui manipulations
    def set_user(self, user_name: str | None, wallet_name: str | None):
        """Show the user's initial, name and active wallet.

        Args:
            user_name (str | None): Active user's name; None clears the chip.
            wallet_name (str | None): Active wallet's name; None hides the wallet line.
        """
        name = user_name or ""
        self.avatar.setText(name[:1].upper())
        self.name_label.setText(name)
        self.wallet_label.setText(wallet_name or "")
        self.setToolTip(f"{name} · {wallet_name}" if wallet_name else name)
        self._apply_text_visibility()

    def set_compact(self, compact: bool):
        """Shrink the chip to the avatar only (collapsed sidebar) or restore it.

        Args:
            compact (bool): True shows only the avatar, False shows name, wallet and chevron.
        """
        self._compact = compact
        if compact:
            self._layout.setContentsMargins(4, 8, 4, 8)
            self.setFixedWidth(self.COMPACT_WIDTH)
        else:
            self._layout.setContentsMargins(8, 6, 8, 6)
            self.setMinimumWidth(0)
            self.setMaximumWidth(QWIDGETSIZE_MAX)
        self._apply_text_visibility()

    # helpers
    def _apply_text_visibility(self):
        """Show or hide the text parts according to compact mode and the wallet name."""
        self.name_label.setVisible(not self._compact)
        self.wallet_label.setVisible(not self._compact and bool(self.wallet_label.text()))
        self.chevron.setVisible(not self._compact and self._show_chevron)

    def _update_chevron(self):
        """Re-render the chevron for the current theme."""
        icon = QIcon(f"svg:down_arrow_{Palette.theme()}.svg")
        self.chevron.setPixmap(icon.pixmap(QSize(14, 14)))
