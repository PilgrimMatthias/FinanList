import argparse
import math
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
IMAGES = ROOT / "assets" / "images"
DEFAULT_SOURCE = IMAGES / "app_logo.png"
DEFAULT_ICNS = IMAGES / "app_logo.icns"
DEFAULT_PREVIEW = IMAGES / "app_logo_macos.png"

CANVAS = 1024
BODY = 824                 # Apple's squircle size on a 1024 canvas
SQUIRCLE_EXPONENT = 5.0    # superellipse ≈ Apple's continuous-corner shape
SUPERSAMPLE = 4            # draw the mask large, downscale for smooth edges

# (file name in .iconset, pixel size) – the set iconutil expects
ICONSET = [
    ("icon_16x16.png", 16), ("icon_16x16@2x.png", 32),
    ("icon_32x32.png", 32), ("icon_32x32@2x.png", 64),
    ("icon_128x128.png", 128), ("icon_128x128@2x.png", 256),
    ("icon_256x256.png", 256), ("icon_256x256@2x.png", 512),
    ("icon_512x512.png", 512), ("icon_512x512@2x.png", 1024),
]


def squircle_mask(size: int) -> Image.Image:
    """Antialiased superellipse mask (L mode) of the given size."""
    big = size * SUPERSAMPLE
    r = big / 2
    n = SQUIRCLE_EXPONENT
    points = []
    for i in range(720):
        t = 2 * math.pi * i / 720
        c, s = math.cos(t), math.sin(t)
        x = r + r * math.copysign(abs(c) ** (2 / n), c)
        y = r + r * math.copysign(abs(s) ** (2 / n), s)
        points.append((x, y))
    mask = Image.new("L", (big, big), 0)
    ImageDraw.Draw(mask).polygon(points, fill=255)
    return mask.resize((size, size), Image.LANCZOS)


def parse_color(value: str) -> tuple[int, int, int, int]:
    value = value.lstrip("#")
    if len(value) != 6:
        raise argparse.ArgumentTypeError("Color must look like #1e1e1e")
    return tuple(int(value[i:i + 2], 16) for i in (0, 2, 4)) + (255,)


def build_body(source: Image.Image, background, logo_scale: float) -> Image.Image:
    """Return the opaque BODY×BODY squircle with the artwork on it."""
    mask = squircle_mask(BODY)

    if background is None:
        # Full-bleed: crop to square, fill the body, clip to squircle.
        side = min(source.size)
        left = (source.width - side) // 2
        top = (source.height - side) // 2
        art = source.crop((left, top, left + side, top + side))
        art = art.resize((BODY, BODY), Image.LANCZOS)
    else:
        # Logo on a solid squircle background.
        art = Image.new("RGBA", (BODY, BODY), background)
        logo = source.copy()
        logo.thumbnail((int(BODY * logo_scale),) * 2, Image.LANCZOS)
        offset = ((BODY - logo.width) // 2, (BODY - logo.height) // 2)
        art.alpha_composite(logo, offset)

    body = Image.new("RGBA", (BODY, BODY), (0, 0, 0, 0))
    body.paste(art, (0, 0), mask)
    return body


def warn_if_translucent(body: Image.Image) -> None:
    """macOS 26 puts icons with see-through bodies into a gray box."""
    inside = squircle_mask(BODY).point(lambda m: 255 if m == 255 else 0)
    clear = body.getchannel("A").point(lambda a: 255 if a < 250 else 0)
    clear_inside = ImageChops.multiply(clear, inside)
    see_through = clear_inside.histogram()[255] / max(inside.histogram()[255], 1)
    if see_through > 0.01:
        print(f"⚠️  {see_through:.0%} of the icon body is transparent. macOS 26 may "
              "show it in a gray box. Use --background \"#rrggbb\" for a logo "
              "with a transparent background.")


def make_master(source_path: Path, background, logo_scale: float) -> Image.Image:
    source = Image.open(source_path).convert("RGBA")
    if min(source.size) < BODY:
        print(f"⚠️  Source is {source.width}×{source.height}; at least "
              f"{BODY}×{BODY} is recommended (1024 is ideal).")
    body = build_body(source, background, logo_scale)
    if background is None:
        warn_if_translucent(body)
    master = Image.new("RGBA", (CANVAS, CANVAS), (0, 0, 0, 0))
    offset = (CANVAS - BODY) // 2
    master.alpha_composite(body, (offset, offset))
    return master


def write_icns(master: Image.Image, target: Path) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    iconutil = shutil.which("iconutil")
    if iconutil:
        with tempfile.TemporaryDirectory() as tmp:
            iconset = Path(tmp) / "icon.iconset"
            iconset.mkdir()
            for name, size in ICONSET:
                master.resize((size, size), Image.LANCZOS).save(iconset / name)
            subprocess.run([iconutil, "-c", "icns", str(iconset), "-o", str(target)],
                           check=True)
    else:
        # Pillow writes all standard sizes from the 1024 master.
        master.save(target, format="ICNS")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--source", type=Path, default=DEFAULT_SOURCE)
    parser.add_argument("--output", type=Path, default=DEFAULT_ICNS)
    parser.add_argument("--preview", type=Path, default=DEFAULT_PREVIEW,
                        help="Also save the padded 1024 PNG for checking.")
    parser.add_argument("--background", type=parse_color, default=None,
                        help='Squircle color for a transparent logo, e.g. "#1e1e1e".')
    parser.add_argument("--logo-scale", type=float, default=0.65,
                        help="Logo size relative to the squircle (with --background).")
    args = parser.parse_args()

    if not args.source.exists():
        sys.exit(f"Source image not found: {args.source}")

    master = make_master(args.source, args.background, args.logo_scale)
    master.save(args.preview)
    write_icns(master, args.output)
    print(f"Preview: {args.preview}\nIcon:    {args.output}")


if __name__ == "__main__":
    main()
