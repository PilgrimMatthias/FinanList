import shutil
import subprocess
import sys
from pathlib import Path

APP_NAME = "FinanList"
VERSION = "2.0.0.0"

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
DIST = HERE / "dist"
APP = ROOT / "build" / f"{APP_NAME}.app"
VOLUME_ICON = ROOT / "assets" / "images" / "app_logo.icns"
DMG = DIST / f"{APP_NAME}-{VERSION}.dmg"
BUILD_DIR = ROOT / "build"


def check_build_app() -> None:
    src = Path(BUILD_DIR) / "main.app"
    dst = Path(BUILD_DIR) / f"{APP_NAME}.app"

    if not src.exists() or dst.exists():
        sys.exit("Missing {APP} – run the Nuitka build first")
    if dst.exists():
        shutil.rmtree(dst)
    src.rename(dst)


def check_environment() -> None:
    if sys.platform != "darwin":
        sys.exit("DMG packaging only works on macOS.")
    if not APP.exists():
        sys.exit(
            f"Missing {APP} – run the Nuitka build first "
            f"(with --macos-app-name={APP_NAME})."
        )
    try:
        import dmgbuild  # noqa: F401
    except ImportError:
        sys.exit("dmgbuild not installed: pip install dmgbuild")


def verify_signature() -> None:
    """Nuitka ad-hoc signs the bundle; a broken signature = 'app is damaged' on launch."""
    result = subprocess.run(
        ["codesign", "--verify", "--deep", "--strict", str(APP)],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        sys.exit(f"Signature check failed:\n{result.stderr}")


def build_dmg() -> None:
    import dmgbuild

    DIST.mkdir(parents=True, exist_ok=True)
    DMG.unlink(missing_ok=True)

    settings = {
        "format": "UDZO",
        "files": [str(APP)],
        "symlinks": {"Applications": "/Applications"},
        "icon_locations": {f"{APP.name}": (140, 120), "Applications": (500, 120)},
        "window_rect": ((100, 100), (640, 300)),
        "icon_size": 100,
    }
    if VOLUME_ICON.exists():
        settings["icon"] = str(VOLUME_ICON)

    dmgbuild.build_dmg(str(DMG), APP_NAME, settings=settings)


def main() -> None:
    check_build_app()
    check_environment()
    verify_signature()
    build_dmg()
    print(f"DMG created: {DMG}")


if __name__ == "__main__":
    main()
