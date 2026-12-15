from PySide6.QtWidgets import QWidget, QLabel, QComboBox, QVBoxLayout, QHBoxLayout
from PySide6.QtCore import Qt


class ComboBox(QWidget):
    def __init__(
        self,
        parent=None,
        text: str = None,
        sub_text: str = None,
        placeholder: str = None,
        values: list[tuple[str, any]] = [],
        default_value: str = None,
        default_data=None,
        label_position: str = "top",
        on_change=None,
    ):
        """
        Combo box with placeholder and label of the box.

        Args:
            text (str, optional): text for label. Defaults to None.
            placeholder (str, optional): placeholder for combobox. Defaults to None.
            values (list, optional): list of values for the combobox. Defaults to [].
            default_value (str, optional): default value to combobox. Defaults to None.
            default_data (any, optional): data of the item to pre-select; use it
                instead of default_value when display texts are translated.
                Defaults to None.
            label_position (str, optional): "top" stacks the label above the box,
                "left" puts it on the same line, before the box. Defaults to "top".
        """
        super().__init__()

        if label_position == "left":
            self.widget_layout = QHBoxLayout(self)
            self.widget_layout.setContentsMargins(0, 0, 0, 0)
            self.widget_layout.setSpacing(8)
        else:
            self.widget_layout = QVBoxLayout(self)
            self.widget_layout.setContentsMargins(0, 5, 0, 5)
            self.widget_layout.setSpacing(5)

        self.label = QLabel(self)

        self.label.setObjectName("inputLabel")

        self.label = QLabel(self)
        self.label.setObjectName("inputLabel")
        self.sub_label = QLabel(self)
        self.sub_label.setObjectName("inputSubLabel")
        self.sub_label.setAlignment(Qt.AlignmentFlag.AlignLeft)
        self.sub_label.hide()

        if text is not None:
            self.label.setText(text)

        if sub_text is not None:
            self.sub_label.setText(sub_text)
            self.sub_label.show()

        self.combo_box = QComboBox(self)
        self.add_items_with_data(items=values)

        if default_value is not None:
            self.combo_box.setCurrentText(default_value)

        if default_data is not None:
            self.set_data(default_data)

        if on_change is not None:
            self.combo_box.currentIndexChanged.connect(on_change)

        if placeholder is not None:
            self.combo_box.setPlaceholderText(placeholder)

        self.widget_layout.addWidget(self.label)
        self.widget_layout.addWidget(self.sub_label)
        self.widget_layout.addWidget(self.combo_box)

    def add_items_with_data(self, items: list[tuple[str, any]]):
        """items is a list of (display_text, data) tuples."""
        self.combo_box.clear()
        for data, text in items:
            self.combo_box.addItem(text, userData=data)

    def get_value(self):
        """get currently selected value"""
        return self.combo_box.currentText()

    def get_data(self):
        """Returns the userData of the currently selected item."""
        return self.combo_box.currentData()

    def set_value(self, value):
        self.combo_box.setCurrentText(value)

    def update_items(self, items: list[str]):
        """Update items in combobox"""

        self.combo_box.blockSignals(True)
        self.combo_box.clear()

        self.combo_box.insertItems(0, items)
        self.combo_box.setCurrentText(items[0])
        self.combo_box.blockSignals(False)

    def set_label(self, text: str | None) -> None:
        """Set the label above (or before) the box.

        Args:
            text (str | None): Label text.
        """
        self.label.setText(text or "")

    def set_sub_text(self, text: str | None) -> None:
        """Set the muted helper line and show it only when it has text.

        Args:
            text (str | None): Helper text.
        """
        self.sub_label.setText(text or "")
        self.sub_label.setVisible(bool(text))

    def set_placeholder(self, text: str | None) -> None:
        """Set the placeholder shown when nothing is selected.

        Args:
            text (str | None): Placeholder text.
        """
        self.combo_box.setPlaceholderText(text or "")

    def set_item_texts(self, texts: list[str]) -> None:
        """Replace the display texts of existing items, in order.

        Item data and the current index are kept and no signal is emitted, so a
        language switch never changes the selection.

        Args:
            texts (list[str]): New display texts, one per item.
        """
        blocked = self.combo_box.blockSignals(True)
        for index, text in enumerate(texts[: self.combo_box.count()]):
            self.combo_box.setItemText(index, text)
        self.combo_box.blockSignals(blocked)

    def set_data(self, data) -> None:
        """Select the item holding the given data; unknown data is ignored.

        Args:
            data (any): userData of the item to select.
        """
        index = self.combo_box.findData(data)
        if index >= 0:
            self.combo_box.setCurrentIndex(index)

    def is_filled(self):
        """check if text input is filled"""
        if self.combo_box.currentText() == "":
            return False
        return True
