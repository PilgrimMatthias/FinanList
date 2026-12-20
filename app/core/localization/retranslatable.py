from PySide6.QtCore import QEvent


class Retranslatable:
    """Mixin for widgets whose texts must follow a live language switch."""

    def changeEvent(self, event):
        """Re-set texts when Qt reports a language change.

        Args:
            event (QEvent): Change event delivered by Qt.
        """
        if event.type() == QEvent.Type.LanguageChange:
            self.retranslate_ui()
        super().changeEvent(event)

    def retranslate_ui(self) -> None:
        """Set every user-visible text of the widget in the active language."""
        raise NotImplementedError
