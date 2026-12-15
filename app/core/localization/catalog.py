from PySide6.QtCore import QTranslator

from .languages import Language
from .manager import TRANSLATIONS_DIR

_translators: dict[Language, QTranslator | None] = {}


def _translator(language: Language) -> QTranslator | None:
    """Return a cached, not installed translator for a language.

    Args:
        language (Language): Language to load.

    Returns:
        QTranslator | None: Loaded translator, or None when the file is missing.
    """
    if language not in _translators:
        translator = QTranslator()
        loaded = translator.load(str(TRANSLATIONS_DIR / language.qm_name))
        _translators[language] = translator if loaded else None
    return _translators[language]


def translations_of(context: str, source: str) -> list[str]:
    """Return the source text and its translation in every supported language.

    Args:
        context (str): Translation context.
        source (str): Source (English) text.

    Returns:
        list[str]: Distinct forms, source first.
    """
    forms = [source]
    for language in Language:
        translator = _translator(language)
        if translator is None:
            continue
        text = translator.translate(context, source)
        if text and text not in forms:
            forms.append(text)
    return forms


def _normalize(text: str) -> str:
    """Lower-case text with collapsed whitespace, for comparison."""
    return " ".join(str(text).split()).casefold()


def match_source(text: str, context: str, sources: list[str]) -> str | None:
    """Find the source text whose form in any language equals ``text``.

    Comparison ignores case and extra whitespace.

    Args:
        text (str): Text to look up, e.g. a header read from a file.
        context (str): Translation context of the sources.
        sources (list[str]): Candidate source texts.

    Returns:
        str | None: Matching source text, or None when nothing matches.
    """
    wanted = _normalize(text)
    if not wanted:
        return None
    for source in sources:
        if any(_normalize(form) == wanted for form in translations_of(context, source)):
            return source
    return None
