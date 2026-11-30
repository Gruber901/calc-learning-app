"""Make the MSIX tile images in msix/Assets/ from assets/icon.png.

Run from the project root after changing the icon:  python msix/make_logos.py
The PNGs are committed, so builds don't need this.

Square/Store logos are the icon centered on a transparent canvas; the wide tile puts
it on the app's background color. Each gets a scale-100 and scale-200 file, and the
44x44 app icon also gets unplated targetsize-* files for the taskbar and Start list.
"""
from pathlib import Path

from PIL import Image

ROOT = Path.cwd()
ICON = ROOT / "assets" / "icon.png"
OUT = ROOT / "msix" / "Assets"
BG = (0x1E, 0x1F, 0x29, 255)        # PALETTE["bg"]

# name -> (width, height, icon size as a share of the height, background)
TILES = {
    "Square44x44Logo": (44, 44, 1.0, None),
    "Square150x150Logo": (150, 150, 0.66, None),
    "Wide310x150Logo": (310, 150, 0.66, BG),
    "StoreLogo": (50, 50, 1.0, None),
}
TARGET_SIZES = (16, 24, 32, 48, 256)


def tile(icon, w, h, share, bg):
    canvas = Image.new("RGBA", (w, h), bg or (0, 0, 0, 0))
    side = round(h * share)
    small = icon.resize((side, side), Image.LANCZOS)
    canvas.alpha_composite(small, ((w - side) // 2, (h - side) // 2))
    return canvas


def main():
    icon = Image.open(ICON).convert("RGBA")
    OUT.mkdir(parents=True, exist_ok=True)
    for name, (w, h, share, bg) in TILES.items():
        for scale in (100, 200):
            k = scale / 100
            img = tile(icon, round(w * k), round(h * k), share, bg)
            img.save(OUT / f"{name}.scale-{scale}.png")
    for size in TARGET_SIZES:
        img = icon.resize((size, size), Image.LANCZOS)
        img.save(OUT / f"Square44x44Logo.targetsize-{size}.png")
        img.save(OUT / f"Square44x44Logo.targetsize-{size}_altform-unplated.png")
    print(f"wrote {len(list(OUT.glob('*.png')))} images to {OUT}")


if __name__ == "__main__":
    main()
