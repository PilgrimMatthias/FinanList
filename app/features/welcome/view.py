from pathlib import Path

from PySide6.QtCore import QCoreApplication, QSize, Qt, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from app.config import WELCOME_IMAGES_DIR, WELCOME_DIALOG_WIDTH, WELCOME_DIALOG_HEIGHT
from app.core.localization import DEFAULT_LANGUAGE, Language, Retranslatable
from app.core.theme.palette import Palette, palette_signals
from app.core.widgets.buttons import PushButton
from app.core.widgets.svg_icon import ICON_SIZE, svg_icon, svg_pixmap

from .steps import WELCOME_STEPS, WelcomeStep
from .widgets import WelcomeIntroPanel

IMAGE_WIDTH, IMAGE_HEIGHT = 560, 340


def _step_text(text: str) -> str:
    """Translate a text from WELCOME_STEPS.

    Args:
        text (str): Source text marked with QT_TRANSLATE_NOOP("WelcomeSteps", ...).

    Returns:
        str: Text in the active language.
    """
    return QCoreApplication.translate("WelcomeSteps", text)


def _label(text: str, object_name: str, wrap: bool = True) -> QLabel:
    """Create a rich-text label with an objectName for QSS.

    Args:
        text (str): Label text, may contain simple HTML (<b>).
        object_name (str): QSS object name.
        wrap (bool): Whether the text word-wraps.

    Returns:
        QLabel: The label.
    """
    label = QLabel(text)
    label.setObjectName(object_name)
    label.setWordWrap(wrap)
    label.setTextFormat(Qt.TextFormat.RichText)
    return label


class _StepPage(Retranslatable, QWidget):
    """One page of the tour: image (or intro panel) on the left, text and numbered items on the right."""

    def __init__(
        self, step: WelcomeStep, image_dir: Path, parent: QWidget | None = None
    ):
        super().__init__(parent)

        self._step = step
        self._image_dir = image_dir
        self._texts: list[tuple[QLabel, str]] = []

        self._init_view()

    def _init_view(self):
        """Build the image and the text column."""
        row = QHBoxLayout(self)
        row.setContentsMargins(28, 0, 28, 20)
        row.setSpacing(24)

        if self._step.widget == "intro":
            self.image = WelcomeIntroPanel(self)
        else:
            self.image = QLabel(self)
            self.image.setObjectName("welcomeImage")
            self.image.setFixedSize(IMAGE_WIDTH, IMAGE_HEIGHT)
            self._load_image()
        row.addWidget(self.image, 0, Qt.AlignmentFlag.AlignTop)

        column = QVBoxLayout()
        column.setSpacing(14)
        if self._step.lead:
            column.addWidget(self._text_label(self._step.lead, "welcomeLead"))
        if self._step.intro:
            column.addWidget(self._text_label(self._step.intro, "welcomeIntro"))
        for number, (title, text) in enumerate(self._step.items, 1):
            column.addLayout(self._item_layout(number, title, text))
        for note in self._step.notes:
            column.addWidget(self._text_label(note, "welcomeIntro"))
        column.addStretch()
        row.addLayout(column, 1)

        self.retranslate_ui()

    # ui manipulations
    def retranslate_ui(self) -> None:
        """Set the step texts in the active language."""
        for label, source in self._texts:
            label.setText(_step_text(source))

    # helpers
    def _text_label(self, source: str, object_name: str) -> QLabel:
        """Create a label whose text follows the active language.

        Args:
            source (str): Source text from WELCOME_STEPS.
            object_name (str): QSS object name.

        Returns:
            QLabel: The label (text is set by retranslate_ui).
        """
        label = _label("", object_name)
        self._texts.append((label, source))
        return label

    def _load_image(self):
        """Load the step image; 1120 px wide files are shown at 2x for HiDPI sharpness."""
        pixmap = QPixmap(str(self._image_dir / self._step.image))
        if pixmap.isNull():
            self.image.setText(self._step.image)
            self.image.setAlignment(Qt.AlignmentFlag.AlignCenter)
            return
        pixmap.setDevicePixelRatio(pixmap.width() / IMAGE_WIDTH)
        self.image.setPixmap(pixmap)

    def _item_layout(self, number: int, title: str, text: str) -> QGridLayout:
        """Build one numbered item (circle number, bold title, muted text).

        Args:
            number (int): Number shown in the circle; matches the marker in the image.
            title (str): Item title.
            text (str): Item description.

        Returns:
            QGridLayout: Layout with the item.
        """
        item = QGridLayout()
        item.setHorizontalSpacing(10)
        item.setVerticalSpacing(2)
        number_label = QLabel(str(number))
        number_label.setObjectName("welcomeItemNumber")
        number_label.setFixedSize(22, 22)
        item.addWidget(number_label, 0, 0, 2, 1, Qt.AlignmentFlag.AlignTop)
        item.addWidget(self._text_label(title, "welcomeItemTitle"), 0, 1)
        item.addWidget(self._text_label(text, "welcomeItemText"), 1, 1)
        item.setColumnStretch(1, 1)
        return item


class WelcomeDialog(Retranslatable, QDialog):
    """Modal welcome tour with Skip, progress dots and Previous / Next.

    Args:
        user_name (str): Active user's name, filled into titles with {name}.
        language (str): ISO code of the app language; picks the screenshots.
            Unknown codes fall back to English.
        steps (list[WelcomeStep], optional): Steps to show. Defaults to WELCOME_STEPS.
        image_dir (Path): Directory with one image folder per language.
        parent (QWidget, optional): Parent widget.

    Signals:
        finished_tour (bool): True when the user reached the last step, False when
            the tour was skipped or closed early.
    """

    finished_tour = Signal(bool)

    def __init__(
        self,
        user_name: str = "",
        language: str = DEFAULT_LANGUAGE,
        steps: list[WelcomeStep] | None = None,
        image_dir: Path = WELCOME_IMAGES_DIR,
        parent: QWidget | None = None,
    ):
        super().__init__(parent)

        self._user_name = user_name
        self._steps = steps or WELCOME_STEPS
        self._image_dir = image_dir / Language.from_code(language).value
        self._reached_end = False
        self.dots: list[QLabel] = []

        self._init_view()

        self.retranslate_ui()
        self.go(0)

    def _init_view(self):
        """Build the header, the page stack and the footer."""
        self.setObjectName("welcomeDialog")
        self.setModal(True)
        self.setFixedSize(WELCOME_DIALOG_WIDTH, WELCOME_DIALOG_HEIGHT)

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # Header: step label + title, close button
        header = QHBoxLayout()
        header.setContentsMargins(28, 24, 20, 16)
        titles = QVBoxLayout()
        titles.setSpacing(4)
        self.step_label = _label("", "welcomeStepLabel", wrap=False)
        self.title = _label("", "welcomeTitle", wrap=False)
        titles.addWidget(self.step_label)
        titles.addWidget(self.title)
        header.addLayout(titles, 1)
        root.addLayout(header)

        # Pages
        self.stack = QStackedWidget(self)
        for step in self._steps:
            self.stack.addWidget(_StepPage(step, self._image_dir))
        root.addWidget(self.stack, 1)

        # Footer: Skip | dots | Previous Next
        footer = QFrame(self)
        footer.setObjectName("welcomeFooter")
        footer_layout = QHBoxLayout(footer)
        footer_layout.setContentsMargins(28, 16, 28, 16)

        self.skip_btn = QPushButton(footer)
        self.skip_btn.setObjectName("welcomeSkip")
        self.skip_btn.setFixedHeight(40)
        self.skip_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.skip_btn.clicked.connect(self.reject)
        footer_layout.addWidget(self.skip_btn)
        footer_layout.addStretch(1)

        dots_layout = QHBoxLayout()
        dots_layout.setSpacing(6)
        for _ in self._steps:
            dot = QLabel(footer)
            dot.setObjectName("welcomeDot")
            dot.setFixedSize(8, 8)
            self.dots.append(dot)
            dots_layout.addWidget(dot)
        footer_layout.addLayout(dots_layout)
        footer_layout.addStretch(1)

        self.prev_btn = PushButton(
            width=110,
            height=44,
            alternate_look=True,
            on_click=lambda: self.go(self.stack.currentIndex() - 1),
        )
        self.next_btn = PushButton(width=110, height=44, on_click=self._next)
        self.next_btn.setDefault(True)
        footer_layout.addWidget(self.prev_btn)
        footer_layout.addWidget(self.next_btn)
        root.addWidget(footer)

    # ui manipulations
    def retranslate_ui(self) -> None:
        """Set the dialog texts in the active language."""
        self.setWindowTitle(self.tr("Welcome to FinanList"))
        self.skip_btn.setText(self.tr("Skip tour"))
        self.prev_btn.setText(self.tr("Previous"))
        if self.stack.count():
            self.go(self.stack.currentIndex())

    def go(self, index: int) -> None:
        """Show a step and update the header, dots and footer buttons.

        Args:
            index (int): Step index; clamped to the valid range.
        """
        index = max(0, min(index, len(self._steps) - 1))
        self.stack.setCurrentIndex(index)
        step = self._steps[index]
        last = index == len(self._steps) - 1

        self.step_label.setText(
            self.tr("STEP {0} OF {1}").format(index + 1, len(self._steps))
        )
        self.title.setText(self._format_title(_step_text(step.title)))
        self.prev_btn.setEnabled(index > 0)
        self.next_btn.setText(
            self.tr("Start using FinanList") if last else self.tr("Next")
        )
        self.next_btn.set_width(250 if last else 110)
        self.skip_btn.setVisible(not last)

        for i, dot in enumerate(self.dots):
            active = i == index
            dot.setProperty("active", active)
            dot.setFixedSize(20 if active else 8, 8)
            dot.style().unpolish(dot)
            dot.style().polish(dot)
        self._reached_end = self._reached_end or last

    def keyPressEvent(self, event) -> None:
        """Page through the tour with the left / right arrow keys."""
        if event.key() == Qt.Key.Key_Right:
            self._next()
        elif event.key() == Qt.Key.Key_Left:
            self.go(self.stack.currentIndex() - 1)
        else:
            super().keyPressEvent(event)

    def done(self, result: int) -> None:
        """Emit finished_tour however the dialog is closed."""
        self.finished_tour.emit(self._reached_end)
        super().done(result)

    # helpers
    def _next(self) -> None:
        """Go to the next step, or close the tour on the last one."""
        if self.stack.currentIndex() == len(self._steps) - 1:
            self.accept()
        else:
            self.go(self.stack.currentIndex() + 1)

    def _format_title(self, title: str) -> str:
        """Fill in {name}; drop ", {name}" when there is no user name.

        Args:
            title (str): Step title template.

        Returns:
            str: Title to display.
        """
        if self._user_name:
            return title.format(name=self._user_name)
        return title.replace(", {name}", "").replace("{name}", "")


class WelcomeShowButton(Retranslatable, QPushButton):
    """Big Settings › Help button that opens the welcome tour.

    Layout: round play icon, title + hint, chevron. Styled by QSS:
    QPushButton#welcomeShowButton, QLabel#welcomeShowIcon / #welcomeShowTitle / #welcomeShowHint.
    """

    ICON_CIRCLE = 40

    def __init__(
        self,
        user_name_provider=None,
        language_provider=None,
        parent: QWidget | None = None,
    ):
        """
        Args:
            user_name_provider (callable, optional): Returns the active user's name when
                the tour opens, so the welcome title is personalised.
            language_provider (callable, optional): Returns the app's language code when
                the tour opens, so the screenshots match it.
            parent (QWidget, optional): Parent widget; the tour is parented to its window.
        """
        super().__init__(parent)

        self._user_name_provider = user_name_provider
        self._language_provider = language_provider

        self._init_view()

        self._refresh_icons()
        palette_signals.changed.connect(lambda _theme: self._refresh_icons())
        self.clicked.connect(self._open_tour)

    def _init_view(self):
        """Build the icon circle, the two text lines and the chevron."""
        self.setObjectName("welcomeShowButton")
        self.setFixedHeight(72)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(16, 0, 16, 0)
        layout.setSpacing(14)

        self.icon_label = QLabel(self)
        self.icon_label.setObjectName("welcomeShowIcon")
        self.icon_label.setFixedSize(self.ICON_CIRCLE, self.ICON_CIRCLE)
        self.icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        texts = QVBoxLayout()
        texts.setSpacing(2)
        texts.setContentsMargins(0, 0, 0, 0)
        self.title_label = QLabel(self)
        self.title_label.setObjectName("welcomeShowTitle")
        self.hint_label = QLabel(self)
        self.hint_label.setObjectName("welcomeShowHint")
        texts.addStretch()
        texts.addWidget(self.title_label)
        texts.addWidget(self.hint_label)
        texts.addStretch()

        self.chevron = QLabel(self)
        self.chevron.setFixedSize(QSize(20, 20))

        for label in (self.icon_label, self.title_label, self.hint_label, self.chevron):
            # Clicks go to the button underneath
            label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

        layout.addWidget(self.icon_label)
        layout.addLayout(texts, 1)
        layout.addWidget(self.chevron)

        self.retranslate_ui()

    # ui manipulations
    def retranslate_ui(self) -> None:
        """Set the button texts in the active language."""
        self.setToolTip(self.tr("A 2-minute tour of the main screens"))
        self.setAccessibleName(self.tr("Show welcome screen"))
        self.title_label.setText(self.tr("Show welcome screen"))
        self.hint_label.setText(self.tr("A 2-minute tour of the main screens"))

    def _open_tour(self):
        """Open the welcome tour as a modal dialog over this button's window."""
        user_name = self._user_name_provider() if self._user_name_provider else ""
        language = (
            self._language_provider() if self._language_provider else DEFAULT_LANGUAGE
        )
        WelcomeDialog(
            user_name=user_name or "", language=language, parent=self.window()
        ).exec()

    # helpers
    def _refresh_icons(self):
        """Recolour the play icon and chevron for the current theme."""
        self.icon_label.setPixmap(
            svg_pixmap("help_play", Palette.hex("on_primary"), size=22)
        )
        self.chevron.setPixmap(
            svg_pixmap("chevron_right", Palette.hex("accent"), size=20)
        )
