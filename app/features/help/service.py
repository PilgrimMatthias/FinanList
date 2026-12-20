from PySide6.QtCore import QUrl
from PySide6.QtGui import QDesktopServices, QGuiApplication

from app.config import APP_NAME, APP_VERSION, CONTACT_EMAIL, GITHUB_URL


class HelpService:
    """Contact details for the Help & contact dialog and the actions on them.
    """

    def __init__(
        self,
        email: str = CONTACT_EMAIL,
        github_url: str = GITHUB_URL,
        version: str = APP_VERSION,
    ):
        self.email = email.strip()
        self.github_url = github_url.strip()
        self.version = version.strip()

    def has_email(self) -> bool:
        """Return whether a contact e-mail is configured.

        Returns:
            bool: True when the e-mail is not empty.
        """
        return bool(self.email)

    def has_version(self) -> bool:
        """Return whether an app version is known.

        Returns:
            bool: True when the version is not empty.
        """
        return bool(self.version)

    def github_display(self) -> str:
        """Return the GitHub URL without scheme and trailing slash.

        Returns:
            str: Short address shown in the value box
        """
        return (
            self.github_url.removeprefix("https://").removeprefix("http://").rstrip("/")
        )

    def app_label(self) -> str:
        """Return the app name with its version, if known.

        Returns:
            str: E.g. "FinanList 1.4.0", or "FinanList" without a version.
        """
        return f"{APP_NAME} {self.version}".strip()

    def copy_email(self) -> None:
        """Copy the contact e-mail to the system clipboard."""
        QGuiApplication.clipboard().setText(self.email)

    def open_github(self) -> bool:
        """Open the GitHub page in the user's default web browser.

        Returns:
            bool: True when the browser was launched.
        """
        return QDesktopServices.openUrl(QUrl(self.github_url))
