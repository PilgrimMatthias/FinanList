from PySide6.QtWidgets import (
    QSizePolicy,
    QFrame,
)


class Frame(QFrame):
    """
    Custom Frame to build around widget.
    """

    def __init__(
        self, parent=None, min_width=None, max_width=None, add_stylesheet=False
    ):
        # add_stylesheet is kept for call-site compatibility; styling comes from the theme QSS
        super().__init__()

        self.setObjectName("btn_frame")

        if max_width is not None:
            self.setMaximumWidth(max_width)

        if min_width is not None:
            self.setMinimumWidth(min_width)

        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
