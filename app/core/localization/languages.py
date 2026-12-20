from enum import StrEnum


class Language(StrEnum):
    """Languages supported by the application.

    The value is the ISO code stored in QSettings. ``native_name`` is shown in
    the language picker and is never translated.
    """

    EN = "en"
    PL = "pl"

    @property
    def native_name(self) -> str:
        """Return the language name written in that language.

        Returns:
            str: Native language name, e.g. "Polski".
        """
        return _NATIVE_NAMES[self]

    @property
    def qm_name(self) -> str:
        """Return the base name of the application's compiled translation file.

        Returns:
            str: File name without the directory, e.g. "finanlist_pl.qm".
        """
        return f"finanlist_{self.value}.qm"

    @property
    def qtbase_qm_name(self) -> str:
        """Return the file name of Qt's own translation for this language.

        Returns:
            str: File name, e.g. "qtbase_pl.qm".
        """
        return f"qtbase_{self.value}.qm"

    @classmethod
    def from_code(cls, code: str) -> "Language":
        """Return the language for an ISO code, falling back to the default.

        Args:
            code (str): ISO code, e.g. "pl".

        Returns:
            Language: Matching language, or ``DEFAULT_LANGUAGE`` if unknown.
        """
        try:
            return cls(code)
        except ValueError:
            return DEFAULT_LANGUAGE


_NATIVE_NAMES = {
    Language.EN: "English",
    Language.PL: "Polski",
}

# Source language of every string in the code - needs no translator.
DEFAULT_LANGUAGE = Language.EN
