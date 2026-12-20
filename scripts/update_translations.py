import shutil
import subprocess
import sys
from pathlib import Path

import PySide6

ROOT = Path(__file__).resolve().parent.parent
SOURCES_DIR = ROOT / "app"
TRANSLATIONS_DIR = ROOT / "app" / "core" / "localization" / "translations"
QT_TRANSLATIONS_DIR = Path(PySide6.__file__).parent / "Qt" / "translations"

# One .ts file per language. English is the source language: its file only
# holds the plural forms of "%n ..." texts, everything else falls back to source.
LANGUAGES = ["en", "pl"]


def collect_sources() -> list[str]:
    """Return every Python source file to scan for translatable strings.

    Returns:
        list[str]: Paths of .py files under app/.
    """
    return [str(path) for path in sorted(SOURCES_DIR.rglob("*.py"))]


def lupdate(lang: str) -> None:
    """Extract strings from the sources into the language's .ts file.

    Args:
        lang (str): Language code.
    """
    ts_file = TRANSLATIONS_DIR / f"finanlist_{lang}.ts"
    subprocess.run(
        ["pyside6-lupdate", *collect_sources(), "-no-obsolete",
         "-source-language", "en", "-target-language", lang, "-ts", str(ts_file)],
        check=True,
    )


def lrelease(lang: str) -> None:
    """Compile the language's .ts file and copy Qt's own translation next to it.

    Args:
        lang (str): Language code.
    """
    ts_file = TRANSLATIONS_DIR / f"finanlist_{lang}.ts"
    subprocess.run(["pyside6-lrelease", str(ts_file)], check=True)
    qtbase = QT_TRANSLATIONS_DIR / f"qtbase_{lang}.qm"
    if lang != "en" and qtbase.exists():
        shutil.copy2(qtbase, TRANSLATIONS_DIR / qtbase.name)


def main() -> None:
    """Run lupdate (unless --release) and lrelease for every language."""
    TRANSLATIONS_DIR.mkdir(parents=True, exist_ok=True)
    release_only = "--release" in sys.argv
    for lang in LANGUAGES:
        if not release_only:
            lupdate(lang)
        lrelease(lang)


if __name__ == "__main__":
    main()
