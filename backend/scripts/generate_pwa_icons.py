"""Generate PWA / touch icons for the frontend from the SMART FIX 3D logo geometry.

Outputs (frontend/public): icon-192.png, icon-512.png, apple-touch-icon.png.
Coordinates follow the favicon.svg viewBox (0..64) with the same colours.
"""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw

OUT_DIR = Path(__file__).resolve().parents[2] / "frontend" / "public"
BG = "#111714"
HEX_FILL = "#171f19"
STOPS = [
    (0.0, (185, 236, 216)),  # #b9ecd8
    (0.5, (60, 196, 149)),   # #3cc495
    (1.0, (56, 185, 138)),   # #38b98a
]
HEXAGON = [(32, 6), (55, 19), (55, 45), (32, 58), (9, 45), (9, 19)]
PLUS_LINES = [((22, 22), (22, 42)), ((42, 22), (42, 42)), ((22, 32), (42, 32))]


def grad_color(diag: float) -> tuple[int, int, int]:
    """Colour for a point where diag = x + y in viewBox units (0..128)."""
    s = max(0.0, min(1.0, diag / 128.0))
    for (a, ca), (b, cb) in zip(STOPS, STOPS[1:]):
        if s <= b:
            k = (s - a) / (b - a)
            return tuple(round(ca[i] + (cb[i] - ca[i]) * k) for i in range(3))
    return STOPS[-1][1]


def draw_grad_line(draw: ImageDraw.ImageDraw, p1: tuple[float, float], p2: tuple[float, float], width: int, unit: float) -> None:
    x1, y1 = p1[0] * unit, p1[1] * unit
    x2, y2 = p2[0] * unit, p2[1] * unit
    steps = max(2, int(max(abs(x2 - x1), abs(y2 - y1)) / 2))
    for i in range(steps):
        t0, t1 = i / steps, (i + 1) / steps
        ax, ay = x1 + (x2 - x1) * t0, y1 + (y2 - y1) * t0
        bx, by = x1 + (x2 - x1) * t1, y1 + (y2 - y1) * t1
        col = grad_color(((ax + bx) / 2 + (ay + by) / 2) / unit)
        draw.line((ax, ay, bx, by), fill=col, width=width)
    r = width / 2
    for px, py in ((x1, y1), (x2, y2)):
        col = grad_color((px + py) / unit)
        draw.ellipse((px - r, py - r, px + r, py + r), fill=col)


def make_icon(size: int) -> Image.Image:
    scale = 4
    px = size * scale
    img = Image.new("RGB", (px, px), BG)
    draw = ImageDraw.Draw(img)
    unit = px / 64.0

    draw.polygon([(x * unit, y * unit) for x, y in HEXAGON], fill=HEX_FILL)
    outline = max(1, round(2.5 * unit))
    for i, start in enumerate(HEXAGON):
        draw_grad_line(draw, start, HEXAGON[(i + 1) % len(HEXAGON)], outline, unit)

    bar = max(1, round(5.4 * unit))
    for p1, p2 in PLUS_LINES:
        draw_grad_line(draw, p1, p2, bar, unit)

    return img.resize((size, size), Image.LANCZOS)


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for name, size in (("icon-192.png", 192), ("icon-512.png", 512), ("apple-touch-icon.png", 180)):
        path = OUT_DIR / name
        make_icon(size).save(path, optimize=True)
        print(f"wrote {path}")


if __name__ == "__main__":
    main()
