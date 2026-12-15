from PySide6.QtCore import QEvent, QLocale, QRect, Qt
from PySide6.QtGui import QDoubleValidator, QPainter, QPen
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from app.core.theme.palette import Palette


class TextInput(QWidget):
    def __init__(
        self,
        parent=None,
        text: str = None,
        sub_text: str = None,
        error_text: str = None,
        placeholder: str = None,
        default_text: str = None,
        validate_number=False,
        is_multiline=False,
    ):
        """
        Text input widget with label at the top and line edit below.

        Args:
            text (str, optional): label text. Defaults to None.
            placeholder (str, optional): placeholder for combobox. Defaults to None.
            validate_number (bool, optional): validate number after editing is finished?. Defaults to False.
        """
        super().__init__(parent)
        self.validate_number = validate_number
        self._locale = QLocale(QLocale.Language.English, QLocale.Country.Poland)

        if self.validate_number and is_multiline:
            raise ValueError("Number validation is not supported for multiline input")

        self.widget_layout = QVBoxLayout(self)
        self.widget_layout.setContentsMargins(0, 5, 0, 5)
        self.widget_layout.setSpacing(5)

        title_widget = QWidget(self)
        self.title_widget = title_widget
        title_layout = QHBoxLayout(title_widget)
        title_layout.setContentsMargins(0, 0, 0, 0)
        title_layout.setSpacing(5)

        self.label = QLabel(self)
        self.label.setObjectName("inputLabel")
        self.sub_label = QLabel(self)
        self.sub_label.setObjectName("inputSubLabel")
        self.sub_label.setAlignment(
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignBottom
        )

        if text is not None:
            self.label.setText(text)

        if sub_text is not None:
            self.sub_label.setText(sub_text)

        if text is None and sub_text is None:
            title_widget.hide()

        if is_multiline:
            self.text_input = ResizableTextEdit(self, visible_lines=3)
        else:
            self.text_input = QLineEdit(self)

        if default_text is not None:
            self.text_input.setText(default_text)

        if placeholder is not None:
            self.text_input.setPlaceholderText(placeholder)

        if self.validate_number:
            self._set_number_validator()

        self.error_label = QLabel(self)
        self.error_label.setObjectName("inputSubLabel")
        self.error_label.setProperty("state", "error")
        self.error_label.hide()
        if error_text is not None:
            self.error_label.setText(error_text)

        title_layout.addWidget(self.label)
        title_layout.addWidget(self.sub_label)
        title_layout.addStretch()
        self.widget_layout.addWidget(title_widget)
        self.widget_layout.addWidget(self.text_input)
        self.widget_layout.addWidget(self.error_label)

    def set_helper_text(self, text: str):
        """Helper sentence under the field (caption, ink-subtle)."""
        if not hasattr(self, "_helper_label"):
            self._helper_label = QLabel(self)
            self._helper_label.setObjectName("inputSubLabel")
            self._helper_label.setWordWrap(True)
            index = self.widget_layout.indexOf(self.text_input)
            self.widget_layout.insertWidget(index + 1, self._helper_label)
        self._helper_label.setText(text)
        self._helper_label.setVisible(bool(text))

    def set_amount_style(self, sign: str | None = None, operation: str | None = None):
        """Amount field look: value right-aligned and bold, sign shown at the left.

        `operation` (income / expense / saving / investment) colours the sign
        through QSS (QLabel#amountSign[operation=...]).
        """
        if not isinstance(self.text_input, QLineEdit):
            return
        self.text_input.setObjectName("amountInput")
        self.text_input.setAlignment(
            Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
        )
        if not hasattr(self, "_sign_label"):
            self._sign_label = QLabel(self.text_input)
            self._sign_label.setObjectName("amountSign")
            self._sign_label.setAttribute(
                Qt.WidgetAttribute.WA_TransparentForMouseEvents
            )
            self.text_input.installEventFilter(self)
        self._sign_label.setText(sign or "")
        self._sign_label.setProperty("operation", operation)
        self._sign_label.style().unpolish(self._sign_label)
        self._sign_label.style().polish(self._sign_label)
        self._sign_label.adjustSize()
        self._place_sign()

    def _place_sign(self):
        label = getattr(self, "_sign_label", None)
        if label is None:
            return
        label.move(14, (self.text_input.height() - label.height()) // 2)

    def eventFilter(self, obj, event):
        if obj is self.text_input and event.type() in (
            QEvent.Type.Resize,
            QEvent.Type.Show,
        ):
            self._place_sign()
        return super().eventFilter(obj, event)

    def get_value(self):
        """get value from line edit"""
        if self.validate_number:
            return (
                float(self.text_input.text().replace(" ", "").replace(",", "."))
                if self.text_input.text() != ""
                else 0.0
            )

        if isinstance(self.text_input, QTextEdit):
            return self.text_input.toPlainText().strip()

        return self.text_input.text().strip()

    def set_value(self, value: str):
        "Sets value"
        self.text_input.setText(value)

    def clear(self):
        """clear line edit"""
        self.text_input.clear()

    def is_filled(self):
        """check if text input is filled"""
        if self.text_input.text() == "":
            return False
        return True

    def set_sub_text(self, text: str):
        self.sub_label.setText(text)
        self._update_title_visibility()

    def set_label(self, text: str | None) -> None:
        """Set the label above the input.

        Args:
            text (str | None): Label text.
        """
        self.label.setText(text or "")
        self._update_title_visibility()

    def set_placeholder(self, text: str | None) -> None:
        """Set the placeholder of the input.

        Args:
            text (str | None): Placeholder text.
        """
        self.text_input.setPlaceholderText(text or "")

    def set_error_text(self, text: str | None) -> None:
        """Set the error line shown under the input.

        Args:
            text (str | None): Error text.
        """
        self.error_label.setText(text or "")

    def _update_title_visibility(self) -> None:
        """Show the title row only when the label or the sub label has text."""
        self.title_widget.setVisible(bool(self.label.text() or self.sub_label.text()))

    def toggle_error(self, enabled):
        self.error_label.setVisible(enabled)
        # 2px expense border on the field itself (QSS [state="error"])
        self.text_input.setProperty("state", "error" if enabled else None)
        self.text_input.style().unpolish(self.text_input)
        self.text_input.style().polish(self.text_input)

    def error_visibility(self) -> bool:
        return self.error_label.isVisible()

    def _set_number_validator(self):
        """Set number validator"""
        validator = QDoubleValidator(0, 999999999, 2)
        validator.setNotation(QDoubleValidator.Notation.StandardNotation)
        validator.setLocale(self._locale)
        self.text_input.setValidator(validator)
        self.text_input.editingFinished.connect(self._on_item_changed)

    def _on_item_changed(self):
        """
        Number formatter when editing is finished :
        - Thousand separator: space
        - Decimal separator: dot
        """
        item = self.text_input.text()
        try:
            # Cast to float
            number = float(item.replace(" ", "").replace(",", "."))
            if number.is_integer():
                formatted_number = f"{int(number):,}".replace(",", " ")
            else:
                formatted_number = f"{number:,.2f}".replace(",", " ").replace(
                    ".", ","
                )  # Format full decimal numbers

            self.text_input.setText(formatted_number)
        except ValueError:
            pass  # If it's not a valid integer, do nothing"


class ResizableTextEdit(QTextEdit):
    GRIP_SIZE = 12

    def __init__(self, parent=None, visible_lines=2):
        """
        Resizable text edit for longer text edits.
        On the right bottom corner button is placed with possibility to resize whole box

        Args:
            parent (_type_, optional): _description_. Defaults to None.
            visible_lines (int, optional): _description_. Defaults to 2.
        """
        super().__init__(parent)
        self._dragging = False
        self._visible_lines = visible_lines
        self._drag_start_y = 0
        self._start_height = 0
        self.viewport().installEventFilter(self)
        self._apply_initial_height()
        self.setObjectName("Description")

    def eventFilter(self, obj, event):
        """Event filtering"""
        if obj is not self.viewport():
            return super().eventFilter(obj, event)

        if event.type() == QEvent.Type.MouseButtonPress:
            if self._in_grip(event.position().toPoint()):
                self._dragging = True
                self._drag_start_y = event.globalPosition().toPoint().y()
                self._start_height = self.height()
                return True

        elif event.type() == QEvent.Type.MouseMove:
            if self._dragging:
                dy = event.globalPosition().toPoint().y() - self._drag_start_y
                new_h = max(self._min_height, self._start_height + dy)
                self.setFixedHeight(new_h)
                return True
            if self._in_grip(event.position().toPoint()):
                self.viewport().setCursor(Qt.CursorShape.SizeVerCursor)
            else:
                self.viewport().unsetCursor()

        elif event.type() == QEvent.Type.MouseButtonRelease:
            if self._dragging:
                self._dragging = False
                return True

        return super().eventFilter(obj, event)

    def _apply_initial_height(self):
        """Applying initial height for box"""
        self.ensurePolished()
        fm = self.fontMetrics()
        doc_margin = self.document().documentMargin()
        margins = self.contentsMargins()
        self._base_height = (
            fm.lineSpacing() * self._visible_lines
            + margins.top()
            + margins.bottom()
            + int(doc_margin * 2)
        )
        self._min_height = (
            fm.lineSpacing() * self._visible_lines
            + margins.top()
            + margins.bottom()
            + int(doc_margin * 2)
        )
        self.setFixedHeight(self._base_height)

    def _in_grip(self, pos):
        rect = self.viewport().rect()
        grip_rect = QRect(
            rect.right() - self.GRIP_SIZE,
            rect.bottom() - self.GRIP_SIZE,
            self.GRIP_SIZE,
            self.GRIP_SIZE,
        )
        return grip_rect.contains(pos)

    def paintEvent(self, event):
        super().paintEvent(event)
        painter = QPainter(self.viewport())
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        rect = self.viewport().rect()
        grip_color = Palette.color("checkbox_border")
        pen = QPen(grip_color, 1)
        painter.setPen(pen)

        # Three diagonal lines in bottom-right corner
        for i in range(3):
            offset = 4 + (i * 4)
            painter.drawLine(
                rect.right() - offset,
                rect.bottom(),
                rect.right(),
                rect.bottom() - offset,
            )

        painter.end()
