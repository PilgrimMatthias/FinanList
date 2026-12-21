import os
import shutil
import subprocess
import sys
from pathlib import Path

APP_NAME = "FinanList"
VERSION = "2.0.0.0"

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
DIST = HERE / "dist"
SOURCE = ROOT / "build" / "main.dist"
EXE = SOURCE / f"{APP_NAME}.exe"
ISS = HERE / "packaging" / "finanlist.iss"
ICON = ROOT / "assets" / "images" / "app_logo.ico"


def find_iscc() -> Path:
    """Find ISCC.exe on PATH or in the standard Inno Setup 6 install locations."""
    on_path = shutil.which("ISCC")
    if on_path:
        return Path(on_path)

    candidates = []
    for var in ("ProgramFiles(x86)", "ProgramFiles"):
        base = os.environ.get(var)
        if base:
            candidates.append(Path(base) / "Inno Setup 6" / "ISCC.exe")
    local = os.environ.get("LOCALAPPDATA")  # per-user Inno install
    if local:
        candidates.append(Path(local) / "Programs" / "Inno Setup 6" / "ISCC.exe")

    for path in candidates:
        if path.exists():
            return path
    sys.exit("ISCC.exe not found. Install Inno Setup 6 (https://jrsoftware.org/isinfo.php) "
             "or add its folder to PATH.")


def check_environment() -> None:
    if sys.platform != "win32":
        sys.exit("Inno Setup packaging only works on Windows.")
    missing = [p for p in (EXE, ISS, ICON) if not p.exists()]
    if missing:
        sys.exit("Missing:\n  " + "\n  ".join(map(str, missing)))


def build_installer(iscc: Path) -> None:
    DIST.mkdir(parents=True, exist_ok=True)
    command = [
        str(iscc),
        f"/DAppVersion={VERSION}",
        f"/DSourceDir={SOURCE}",
        f"/DOutputDir={DIST}",
        f"/DAppIcon={ICON}",
        str(ISS),
    ]
    try:
        subprocess.run(command, check=True)
    except subprocess.CalledProcessError:
        sys.exit("Inno Setup failed – see the compiler output above.")


def main() -> None:
    check_environment()
    build_installer(find_iscc())
    print(f"Installer created: {DIST / f'{APP_NAME}-{VERSION}-setup.exe'}")


if __name__ == "__main__":
    main()
