#!/usr/bin/env python3
"""Regenerate the King's Pine brand images: favicon.svg, favicon.ico,
apple-touch-icon.png, icon-512.png and assets/og.png.

Text is converted to outlines from the self-hosted Montserrat variable font, so
the SVGs need no web font. Needs: pip install fonttools brotli; rsvg-convert
and ImageMagick (magick) on PATH.

    python tools/make_brand.py
"""
import subprocess
import tempfile
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

ROOT = Path(__file__).resolve().parent.parent
STATIC = ROOT / "src" / "static"
FONT = STATIC / "assets" / "fonts" / "montserrat-latin.woff2"

INK = "#0b1622"
NAVY = "#0d1b2a"
ACCENT = "#f2b134"
WHITE = "#ffffff"
SOFT = "#a9b6c4"

_fonts = {}


def font(weight):
    if weight not in _fonts:
        f = TTFont(FONT)
        _fonts[weight] = instancer.instantiateVariableFont(f, {"wght": weight})
    return _fonts[weight]


def text_path(text, weight, size, x, y, tracking=0.0):
    """SVG path data for `text` with its baseline at (x, y). Returns (d, width)."""
    f = font(weight)
    upm = f["head"].unitsPerEm
    cmap = f.getBestCmap()
    gs = f.getGlyphSet()
    hmtx = f["hmtx"]
    scale = size / upm
    pen = SVGPathPen(gs)
    cursor = 0.0
    for ch in text:
        name = cmap.get(ord(ch))
        if name is None:
            raise SystemExit(f"glyph missing for {ch!r}")
        tp = TransformPen(pen, (scale, 0, 0, -scale, x + cursor, y))
        gs[name].draw(tp)
        cursor += hmtx[name][0] * scale + tracking * size
    if text:
        cursor -= tracking * size
    return pen.getCommands(), cursor


def bounds_of(text, weight, size):
    """Visible ink box (xmin, ymin, xmax, ymax) in font units scaled, y up."""
    from fontTools.pens.boundsPen import BoundsPen
    f = font(weight)
    gs = f.getGlyphSet()
    cmap = f.getBestCmap()
    upm = f["head"].unitsPerEm
    scale = size / upm
    bp = BoundsPen(gs)
    cursor = 0
    for ch in text:
        name = cmap[ord(ch)]
        tp = TransformPen(bp, (1, 0, 0, 1, cursor, 0))
        gs[name].draw(tp)
        cursor += f["hmtx"][name][0]
    xmin, ymin, xmax, ymax = bp.bounds
    return xmin * scale, ymin * scale, xmax * scale, ymax * scale


def mark_svg(px):
    """Square app icon: gold field, ink KP centred on its ink box."""
    size = px * 0.5
    xmin, ymin, xmax, ymax = bounds_of("KP", 900, size)
    w, h = xmax - xmin, ymax - ymin
    x = (px - w) / 2 - xmin
    y = (px - h) / 2 + ymax  # baseline so the ink box is vertically centred
    d, _ = text_path("KP", 900, size, x, y)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {px} {px}">'
            f'<rect width="{px}" height="{px}" fill="{ACCENT}"/>'
            f'<path fill="{INK}" d="{d}"/></svg>')


def og_svg():
    W, H = 1200, 630
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">',
             f'<rect width="{W}" height="{H}" fill="{NAVY}"/>']
    # faint grid
    grid = "".join(f'<path d="M{x} 0V{H}"/>' for x in range(0, W + 1, 56)) + \
        "".join(f'<path d="M0 {y}H{W}"/>' for y in range(0, H + 1, 56))
    parts.append(f'<g stroke="#2a3e54" stroke-width="1" opacity=".45">{grid}</g>')
    # big outlined KP, bottom right
    d, _ = text_path("KP", 900, 520, 640, 760)
    parts.append(f'<path d="{d}" fill="none" stroke="{ACCENT}" stroke-opacity=".32" stroke-width="2.5"/>')
    # wordmark block
    mxmin, mymin, mxmax, mymax = bounds_of("KP", 900, 40)
    pad_x, pad_y = 12, 12
    box_w = (mxmax - mxmin) + pad_x * 2
    box_h = (mymax - mymin) + pad_y * 2
    parts.append(f'<rect x="80" y="86" width="{box_w:.1f}" height="{box_h:.1f}" fill="{ACCENT}"/>')
    d, _ = text_path("KP", 900, 40, 80 + pad_x - mxmin, 86 + pad_y + mymax)
    parts.append(f'<path d="{d}" fill="{INK}"/>')
    d, _ = text_path("KING'S PINE TECHNOLOGIES", 700, 20, 80 + box_w + 18, 86 + box_h / 2 + 7, tracking=0.22)
    parts.append(f'<path d="{d}" fill="{WHITE}"/>')
    # headline
    for i, (line, color) in enumerate([("Custom software", WHITE), ("solutions for", WHITE), ("New Hampshire", ACCENT)]):
        d, _ = text_path(line, 800, 76, 80, 312 + i * 84)
        parts.append(f'<path d="{d}" fill="{color}"/>')
    d, _ = text_path("kingspine.app", 600, 24, 80, 549)
    parts.append(f'<path d="{d}" fill="{SOFT}"/>')
    parts.append(f'<rect y="{H - 8}" width="{W}" height="8" fill="{ACCENT}"/>')
    parts.append("</svg>")
    return "".join(parts)


def render(svg, out, w, h):
    with tempfile.NamedTemporaryFile("w", suffix=".svg", delete=False) as t:
        t.write(svg)
    subprocess.run(["rsvg-convert", "-w", str(w), "-h", str(h), "-b", "white", t.name, "-o", str(out)], check=True)
    subprocess.run(["magick", str(out), "-alpha", "off", "-strip", str(out)], check=True)


def main():
    icon = mark_svg(64)
    (STATIC / "favicon.svg").write_text(icon)
    big = mark_svg(512)
    render(big, STATIC / "icon-512.png", 512, 512)
    render(big, STATIC / "apple-touch-icon.png", 180, 180)
    with tempfile.TemporaryDirectory() as td:
        p16, p32 = Path(td) / "16.png", Path(td) / "32.png"
        render(icon, p16, 16, 16)
        render(icon, p32, 32, 32)
        subprocess.run(["magick", str(p16), str(p32), str(STATIC / "favicon.ico")], check=True)
    render(og_svg(), STATIC / "assets" / "og.png", 1200, 630)
    print("brand images written")


if __name__ == "__main__":
    main()
