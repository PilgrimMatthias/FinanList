import os, subprocess, sys
from pathlib import Path

VERSION = "2.0.0.0"
ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
DIST = HERE / "dist"
SRC = ROOT / "build" / "main.dist" / "FinanList"

if not SRC.exists():
    sys.exit(f"Missing {SRC} – run the Nuitka build first.")

DIST.mkdir(parents=True, exist_ok=True)
env = {**os.environ, "VERSION": VERSION, "ARCH": "amd64"}

for packager in ("deb", "rpm"):
    subprocess.run(
        ["nfpm", "pkg", "--config", str(HERE / "packaging" / "nfpm.yaml"),
         "--packager", packager, "--target", str(DIST)],
        env=env, check=True, cwd=ROOT,
    )
print("Packages:", *DIST.iterdir(), sep="\n  ")
