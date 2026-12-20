from PySide6.QtCore import (
    QT_TRANSLATE_NOOP,
    QCoreApplication,
    QEasingCurve,
    QParallelAnimationGroup,
    QPropertyAnimation,
    QSize,
    Qt,
    Signal,
)
from PySide6.QtWidgets import (
    QButtonGroup,
    QFrame,
    QHBoxLayout,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from app.core.localization import Retranslatable
from app.core.theme.palette import Palette, palette_signals
from app.core.widgets.buttons import PushButton
from app.core.widgets.svg_icon import ICON_SIZE, svg_icon
from app.core.widgets.user_chip import QWIDGETSIZE_MAX, UserChip

EXPANDED_WIDTH = 220  # sidebar-width token
COLLAPSED_WIDTH = 72
ANIMATION_MS = 180

# (page index in the main stack, label, icon template) in display order
PAGES = [
    (0, QT_TRANSLATE_NOOP("CollapsibleSidebar", "Dashboard"), "nav_dashboard"),
    (1, QT_TRANSLATE_NOOP("CollapsibleSidebar", "Analysis"), "nav_analysis"),
    (2, QT_TRANSLATE_NOOP("CollapsibleSidebar", "History"), "nav_history"),
    (3, QT_TRANSLATE_NOOP("CollapsibleSidebar", "Upcoming"), "nav_upcoming"),
    (5, QT_TRANSLATE_NOOP("CollapsibleSidebar", "Investment"), "nav_investment"),
    (4, QT_TRANSLATE_NOOP("CollapsibleSidebar", "Savings"), "nav_savings"),
    (6, QT_TRANSLATE_NOOP("CollapsibleSidebar", "Categories"), "nav_categories"),
]


def _repolish(widget: QWidget) -> None:
    """Re-apply QSS after a dynamic property change."""
    widget.style().unpolish(widget)
    widget.style().polish(widget)


class CollapsibleSidebar(Retranslatable, QFrame):
    """App sidebar with user chip, Add transaction button and page navigation.

    Signals:
        page_selected (int): A nav button was clicked; carries the page index.
        add_transaction_clicked: The Add transaction button was clicked.
        user_clicked: The user chip was clicked (open the user menu).
        collapsed_changed (bool): The sidebar was collapsed (True) or expanded (False).
        help_clicked: The Help & contact button at the bottom was clicked.
    """

    page_selected = Signal(int)
    add_transaction_clicked = Signal()
    user_clicked = Signal()
    collapsed_changed = Signal(bool)
    help_clicked = Signal()

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)

        # here place variables used in class
        self._collapsed = False
        self.nav: dict[int, QPushButton] = {}

        self._init_view()

        self._refresh_icons()
        palette_signals.changed.connect(lambda _theme: self._refresh_icons())

    def _init_view(self):
        """Build the top row (user chip + toggle), Add transaction button, nav, Help & contact and animation."""
        self.setObjectName("sidebar")
        self.setProperty("collapsed", False)
        self.setFixedWidth(EXPANDED_WIDTH)
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Expanding)

        root = QVBoxLayout(self)
        root.setContentsMargins(16, 24, 16, 24)
        root.setSpacing(4)

        # Top row: user chip + toggle
        self.top_row = QHBoxLayout()
        self.top_row.setSpacing(4)

        self.user_chip = UserChip(self, show_chevron=False)
        self.user_chip.clicked.connect(self.user_clicked)

        self.toggle = QPushButton(self)
        self.toggle.setObjectName("sidebarToggle")
        self.toggle.setFixedSize(32, 32)
        self.toggle.setIconSize(ICON_SIZE)
        self.toggle.setCursor(Qt.CursorShape.PointingHandCursor)
        self.toggle.clicked.connect(lambda: self.set_collapsed(not self._collapsed))

        self.top_row.addWidget(self.user_chip, 1)
        self.top_row.addWidget(self.toggle, 0, Qt.AlignmentFlag.AlignVCenter)
        root.addLayout(self.top_row)

        # Add transaction
        root.addSpacing(16)
        self.add_btn = PushButton(
            height=44,
            on_click=self.add_transaction_clicked.emit,
        )
        self.add_btn.setMinimumWidth(0)
        self.add_btn.setMaximumWidth(QWIDGETSIZE_MAX)
        self.add_btn.setIconSize(QSize(16, 16))
        self.add_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        root.addWidget(self.add_btn)
        root.addSpacing(16)

        # Nav: checkable, one checked at a time (current page)
        self.nav_group = QButtonGroup(self)
        self.nav_group.setExclusive(True)
        for page, label, icon in PAGES:
            btn = QPushButton(self)
            btn.setObjectName("navButton")
            btn.setCheckable(True)
            btn.setFixedHeight(40)
            btn.setIconSize(ICON_SIZE)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setProperty("label", label)
            btn.setProperty("icon_name", icon)
            btn.clicked.connect(lambda _=False, p=page: self.page_selected.emit(p))
            self.nav_group.addButton(btn, page)
            self.nav[page] = btn
            root.addWidget(btn)
        root.addStretch()

        # Help & contact: thin line + plain button (not in the nav group) at the very bottom
        root.addSpacing(8)
        self.help_separator = QFrame(self)
        self.help_separator.setObjectName("sidebarHelpSeparator")
        self.help_separator.setFixedHeight(1)
        root.addWidget(self.help_separator)
        root.addSpacing(8)

        self.help_btn = QPushButton(self)
        self.help_btn.setObjectName("sidebarHelpButton")
        self.help_btn.setFixedHeight(40)
        self.help_btn.setIconSize(ICON_SIZE)
        self.help_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.help_btn.clicked.connect(self.help_clicked)
        root.addWidget(self.help_btn)

        self.retranslate_ui()

        # Width animation (min + max together so the layout follows)
        self._anim = QParallelAnimationGroup(self)
        for prop in (b"minimumWidth", b"maximumWidth"):
            anim = QPropertyAnimation(self, prop, self)
            anim.setDuration(ANIMATION_MS)
            anim.setEasingCurve(QEasingCurve.Type.OutCubic)
            self._anim.addAnimation(anim)
        self._anim.finished.connect(self._after_animation)

    # ui manipulations
    def is_collapsed(self) -> bool:
        """Return whether the sidebar is in the icon-rail state.

        Returns:
            bool: True when collapsed.
        """
        return self._collapsed

    def set_current(self, page: int) -> None:
        """Check the nav button of the current page (mint pill).

        Args:
            page (int): Page index in the main stack.
        """
        btn = self.nav.get(page)
        if btn is not None:
            btn.setChecked(True)

    def set_page_visible(self, page: int, visible: bool) -> None:
        """Show or hide a nav button, e.g. pages that are not ready yet.

        Args:
            page (int): Page index in the main stack.
            visible (bool): Whether the button is shown.
        """
        btn = self.nav.get(page)
        if btn is not None:
            btn.setVisible(visible)

    def set_user(self, user_name: str | None, wallet_name: str | None) -> None:
        """Show the active user and wallet in the chip.

        Args:
            user_name (str | None): Active user's name.
            wallet_name (str | None): Active wallet's name.
        """
        self.user_chip.set_user(user_name, wallet_name)

    def set_collapsed(self, collapsed: bool, animate: bool = True) -> None:
        """Collapse to the 72 px icon rail or expand to 220 px.

        Args:
            collapsed (bool): Target state.
            animate (bool): Animate the width; use False when restoring the saved state.
        """
        if collapsed == self._collapsed:
            return
        self._collapsed = collapsed
        if collapsed:
            self._apply_labels(False)  # hide text first so nothing gets squeezed

        start, end = (
            (EXPANDED_WIDTH, COLLAPSED_WIDTH)
            if collapsed
            else (COLLAPSED_WIDTH, EXPANDED_WIDTH)
        )
        if animate:
            for i in range(self._anim.animationCount()):
                anim = self._anim.animationAt(i)
                anim.setStartValue(start)
                anim.setEndValue(end)
            self._anim.start()
        else:
            self.setFixedWidth(end)
            self._after_animation()

        self.setProperty("collapsed", collapsed)
        _repolish(self)
        for widget in (*self.nav.values(), self.add_btn, self.user_chip, self.help_btn):
            _repolish(widget)
        self._refresh_icons()
        self.collapsed_changed.emit(collapsed)

    def retranslate_ui(self) -> None:
        """Set button texts and tooltips in the active language."""
        self.add_btn.setToolTip(self.tr("Add transaction"))
        for btn in self.nav.values():
            btn.setToolTip(self._nav_label(btn))
        self.help_btn.setToolTip(self.tr("Help & contact"))
        self.help_btn.setAccessibleName(self.tr("Help and contact"))
        # Labels are hidden while collapsed or while the expand animation runs
        self._apply_texts(not self._collapsed and self.width() >= EXPANDED_WIDTH)
        self._apply_toggle_tooltip()

    # helpers
    def _nav_label(self, btn: QPushButton) -> str:
        """Return the translated label of a nav button.

        Args:
            btn (QPushButton): Nav button holding the source label as a property.

        Returns:
            str: Label in the active language.
        """
        return QCoreApplication.translate("CollapsibleSidebar", btn.property("label"))

    def _apply_texts(self, show: bool) -> None:
        """Show translated labels on the buttons, or clear them for the icon rail.

        Args:
            show (bool): True when labels are visible.
        """
        self.add_btn.setText("  " + self.tr("Add transaction") if show else "")
        for btn in self.nav.values():
            btn.setText(f"  {self._nav_label(btn)}" if show else "")
        # "&&" shows a literal "&" (a single "&" marks a keyboard shortcut in button text)
        self.help_btn.setText("  " + self.tr("Help && contact") if show else "")

    def _apply_toggle_tooltip(self) -> None:
        """Set the toggle tooltip for the current collapsed state."""
        self.toggle.setToolTip(
            self.tr("Expand sidebar") if self._collapsed else self.tr("Collapse sidebar")
        )

    def _after_animation(self) -> None:
        """Pin the final width and bring the labels back when expanded."""
        self.setFixedWidth(COLLAPSED_WIDTH if self._collapsed else EXPANDED_WIDTH)
        if not self._collapsed:
            self._apply_labels(True)

    def _apply_labels(self, show: bool) -> None:
        """Switch every element between labelled and icon-only layout.

        Args:
            show (bool): True for the expanded sidebar, False for the icon rail.
        """
        self.user_chip.set_compact(not show)
        self._apply_texts(show)

        side = 16 if show else 12
        self.layout().setContentsMargins(side, 24, side, 24)

        # Collapsed: the toggle sits above the avatar instead of beside it
        self.top_row.setDirection(
            QHBoxLayout.Direction.LeftToRight
            if show
            else QHBoxLayout.Direction.BottomToTop
        )
        self.top_row.setSpacing(4 if show else 12)
        # A stretch factor would push the avatar away from the toggle in the vertical rail
        self.top_row.setStretchFactor(self.user_chip, 1 if show else 0)
        centre = Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignVCenter
        self.top_row.setAlignment(self.user_chip, Qt.AlignmentFlag(0) if show else centre)
        self.top_row.setAlignment(self.toggle, Qt.AlignmentFlag.AlignVCenter if show else centre)

    def _refresh_icons(self) -> None:
        """Recolour all icons for the current theme and state."""
        muted = Palette.hex("text_secondary")
        accent = Palette.hex("accent")
        on_primary = Palette.hex("on_primary")

        self.toggle.setIcon(
            svg_icon("sidebar_expand" if self._collapsed else "sidebar_collapse", muted)
        )
        self._apply_toggle_tooltip()
        self.add_btn.setIcon(svg_icon("plus", on_primary, size=16))
        for btn in self.nav.values():
            btn.setIcon(svg_icon(btn.property("icon_name"), muted, accent))
        self.help_btn.setIcon(svg_icon("help", muted))
