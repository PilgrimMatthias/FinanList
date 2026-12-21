import sys
from pathlib import Path

from PySide6.QtCore import QSize
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication

from app.config import APP_ICON_DIR, APP_LOGO_MACOS

ICON_SIZES = (16, 20, 24, 32, 40, 48, 64, 128, 256, 512)
APP_USER_MODEL_ID = "FinanList.Desktop"


def _is_macos_app_bundle() -> bool:
    """True when running from a packaged .app (the Dock then uses its .icns)."""
    return ".app/Contents/MacOS/" in Path(sys.executable).resolve().as_posix()


def app_icon() -> QIcon:
    """Build the application icon.

    Returns:
        QIcon: Application icon; falls back to the SVG when the PNGs are missing.
    """
    if sys.platform == "darwin" and APP_LOGO_MACOS.exists():
        return QIcon(str(APP_LOGO_MACOS))

    icon = QIcon()
    for size in ICON_SIZES:
        path = APP_ICON_DIR / f"icon-{size}.png"
        if path.exists():
            icon.addFile(str(path), QSize(size, size))
    if icon.isNull():
        icon = QIcon(str(APP_LOGO_SVG))
    return icon


def install_app_icon(app: QApplication) -> None:
    """Set the icon used by every window and dialog of the application.

    Call once, right after creating the QApplication.

    Args:
        app (QApplication): Application to set the icon on.
    """
    if sys.platform == "darwin":
        if not _is_macos_app_bundle():
            app.setWindowIcon(app_icon())
        return

    if sys.platform == "win32":
        try:
            import ctypes

            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
                APP_USER_MODEL_ID
            )
        except (AttributeError, OSError):
            pass
    app.setWindowIcon(app_icon())
