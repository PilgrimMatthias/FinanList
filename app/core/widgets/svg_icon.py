# core/widgets/svg_icon.py
from pathlib import Path

from PySide6.QtCore import QByteArray, QSize, Qt
from PySide6.QtGui import QIcon, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtSvgWidgets import QSvgWidget

from app.config import UI_ICONS_DIR
from app.core.theme.palette import Palette, palette_signals

ICON_SIZE = QSize(20, 20)


class SvgIcon(QSvgWidget):
    """Single-color SVG icon with runtime recoloring."""

    def __init__(self, parent=None, file: str = None, color: str = None):
        super().__init__(parent)
        self._file = file
        self._color = color or Palette.hex("icon")
        self._load()
        palette_signals.changed.connect(self._on_theme_changed)

    def _load(self):
        svg = Path(self._file).read_text(encoding="utf-8")
        svg = svg.replace("{{ICON_COLOR}}", self._color)
        self.load(QByteArray(svg.encode()))

    def set_color(self, color: str):
        self._color = color
        self._load()

    def _on_theme_changed(self, theme: str):
        self.set_color(Palette.hex("icon"))


# helpers
def svg_pixmap(
    name: str, color: str, size: int = 20, dpr: float = 2.0, icon_dir: Path = UI_ICONS_DIR
) -> QPixmap:
    """Render an {{ICON_COLOR}} SVG template from the UI icon folder to a pixmap.

    Args:
        name (str): Icon file name without extension, e.g. "nav_dashboard".
        color (str): Hex colour substituted for {{ICON_COLOR}}.
        size (int): Logical size in px (square).
        dpr (float): Device pixel ratio to render at, 2.0 keeps it sharp on HiDPI.
        icon_dir (Path): Folder with the templates.

    Returns:
        QPixmap: Transparent pixmap with the recoloured icon.
    """
    text = (icon_dir / f"{name}.svg").read_text(encoding="utf-8").replace("{{ICON_COLOR}}", color)
    renderer = QSvgRenderer(QByteArray(text.encode("utf-8")))
    pixmap = QPixmap(int(size * dpr), int(size * dpr))
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    renderer.render(painter)
    painter.end()
    pixmap.setDevicePixelRatio(dpr)
    return pixmap


def svg_icon(name: str, color: str, checked_color: str | None = None, size: int = 20) -> QIcon:
    """Build a QIcon from an {{ICON_COLOR}} template.

    Args:
        name (str): Icon file name without extension.
        color (str): Hex colour for the normal (unchecked) state.
        checked_color (str | None): Hex colour for the checked state, e.g. the current nav item.
        size (int): Logical icon size in px.

    Returns:
        QIcon: Icon with Off/On pixmaps.
    """
    icon = QIcon()
    icon.addPixmap(svg_pixmap(name, color, size), QIcon.Mode.Normal, QIcon.State.Off)
    icon.addPixmap(svg_pixmap(name, checked_color or color, size), QIcon.Mode.Normal, QIcon.State.On)
    return icon
