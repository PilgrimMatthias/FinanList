from PySide6.QtWidgets import (
    QPushButton,
)

# Buttons below this point size get the [size="small"] QSS modifier
SMALL_FONT_THRESHOLD = 9


class PushButton(QPushButton):
    """Application push button, styled entirely from the theme QSS.

    The object name is picked automatically - `secondaryButton` when
    `alternate_look` is set, `primaryButton` otherwise. Pass `object_name`
    explicitly for the other variants (`neutralButton`, `dangerButton`, or any
    feature-specific name).
    """

    def __init__(
        self,
        text="",
        width=140,
        height=40,
        font_size=10,
        alternate_look=False,
        object_name=None,
        on_click=None,
    ):
        """
        Args:
            text (str, optional): text inside button. Defaults to "".
            width (int, optional): width of button. Defaults to 140.
            height (int, optional): height of button. Defaults to 40.
            font_size (int, optional): under 9 the button gets the
                [size="small"] QSS modifier. Defaults to 10.
            alternate_look (bool, optional): outlined look. Selects `secondaryButton`
                when no object name is given. Defaults to False.
            object_name (str, optional): QSS object name. Auto-derived when omitted.
            on_click (_type_, optional): on click method. Defaults to None.
        """
        super().__init__()

        if object_name is None:
            object_name = "secondaryButton" if alternate_look else "primaryButton"
        self.setObjectName(object_name)

        # QSS cannot read the font_size argument, so small buttons are tagged
        # with a property the theme can select on.
        if font_size < SMALL_FONT_THRESHOLD:
            self.setProperty("size", "small")

        self.setText(text)

        self.setMinimumHeight(height)
        self.setMaximumHeight(height)
        self.setMinimumWidth(width)
        self.setMaximumWidth(width)

        if on_click:
            self.clicked.connect(on_click)

    def set_on_click(self, on_click) -> None:
        """set on click method for button"""
        self.clicked.disconnect()
        self.clicked.connect(on_click)

    def set_btn_text(self, text) -> None:
        """set button text"""
        self.setText(text)

    def set_width(self, width: int):
        """Set width for button"""
        self.setMinimumWidth(width)
        self.setMaximumWidth(width)

    def set_variant(self, object_name: str):
        """Switch the QSS variant at runtime."""
        self.setObjectName(object_name)
        self._refresh_style()

    def set_enabled(self, enabled: bool):
        """Enable/disable the button.

        Disabled styling comes from `QPushButton#<object_name>:disabled`.
        """
        self.setEnabled(enabled)

    def _refresh_style(self):
        """Force Qt to re-evaluate QSS selectors after a name/property change."""
        self.style().unpolish(self)
        self.style().polish(self)
        self.update()