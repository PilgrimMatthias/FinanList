import logging
from pathlib import Path

from PySide6.QtCore import QObject, QTranslator
from PySide6.QtWidgets import QApplication

from .languages import DEFAULT_LANGUAGE, Language

TRANSLATIONS_DIR = Path(__file__).resolve().parent / "translations"

logger = logging.getLogger(__name__)


class LocaleManager(QObject):
    """Owns the application's translators and switches the UI language live.
    """

    def __init__(self, app: QApplication):
        """Create the manager.

        Args:
            app (QApplication): Application the translators are installed on.
        """
        super().__init__()

        self.app = app
        self._translators: list[QTranslator] = []
        self._current = DEFAULT_LANGUAGE

    @property
    def current(self) -> Language:
        """Return the active language.

        Returns:
            Language: Currently installed language.
        """
        return self._current

    # ui manipulations
    def set_language(self, code: str) -> None:
        """Switch the application language.

        Falls back to English if the code is unknown or the translation file
        cannot be loaded.

        Args:
            code (str): ISO code of the language, e.g. "pl".
        """
        language = Language.from_code(code)

        self._remove_translators()

        app_translator = self._load(language.qm_name)
        if app_translator is not None:
            # English has a file too: it only holds the plural forms ("%n row(s)")
            self._install(app_translator)
        elif language != DEFAULT_LANGUAGE:
            logger.warning("Missing translation for %s, staying in English", language)
            language = DEFAULT_LANGUAGE
            english = self._load(language.qm_name)
            if english is not None:
                self._install(english)

        if language != DEFAULT_LANGUAGE:
            qt_translator = self._load(language.qtbase_qm_name)
            if qt_translator is not None:
                self._install(qt_translator)

        self._current = language

    # helpers
    def _load(self, file_name: str) -> QTranslator | None:
        """Load a compiled translation file from the translations directory.

        Args:
            file_name (str): ``.qm`` file name.

        Returns:
            QTranslator | None: Loaded translator, or None when loading failed.
        """
        translator = QTranslator(self)
        if translator.load(str(TRANSLATIONS_DIR / file_name)):
            return translator
        return None

    def _install(self, translator: QTranslator) -> None:
        """Install a translator and keep a reference to it.

        Args:
            translator (QTranslator): Translator to install.
        """
        self.app.installTranslator(translator)
        self._translators.append(translator)

    def _remove_translators(self) -> None:
        """Remove every translator installed by this manager."""
        for translator in self._translators:
            self.app.removeTranslator(translator)
        self._translators.clear()
