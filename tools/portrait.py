#!/usr/bin/env python3
"""Turn a photo on a plain light background into data/portrait.json.

Only needed when the photo changes. Requires: pip install pillow numpy opencv-python-headless
Usage: python tools/portrait.py photo.png --crop 185,45,715,690 --lens "330,278,440,358;462,276,570,356"

Coordinates are pixels in the photo. --lens marks sunglass lenses (left;right) and is optional.
Then run python3 tools/build.py. See docs/setup.md.
"""
import argparse
import base64
import io
import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
GLYPHS = " .`':,-~;=+i!lrcvxzsnuoaeXZYUOQmqpdbkhwKRHBNM%#&8W$@"


def box(text):
    return [int(v) for v in text.split(",")]


def bundled_font():
    """The same bold Commit Mono the SVGs embed, so the shading matches what is drawn."""
    fonts = json.loads((ROOT / "data" / "fonts.json").read_text())
    return io.BytesIO(base64.b64decode(fonts["700"]))


def glyph_ramp(font_file):
    """Order glyphs by how much ink they really put down in the font used."""
    font = ImageFont.truetype(font_file, 40)
    ink = []
    for g in dict.fromkeys(GLYPHS):
        im = Image.new("L", (24, 48))
        ImageDraw.Draw(im).text((0, 0), g, font=font, fill=255)
        ink.append((np.asarray(im).mean(), g))
    ink.sort()
    top = ink[-1][0]
    return np.array([i / top for i, _ in ink]), [g for _, g in ink]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("photo")
    ap.add_argument("--crop", type=box, required=True)
    ap.add_argument("--lens", default="")
    ap.add_argument("--cols", type=int, default=124)
    ap.add_argument("--aspect", type=float, default=0.56, help="cell width / cell height")
    a = ap.parse_args()

    rgb = np.asarray(Image.open(a.photo).convert("RGB"))
    x0, y0, x1, y1 = a.crop
    cols = a.cols
    rows = round(cols * a.aspect * (y1 - y0) / (x1 - x0))

    # Background: bright, colourless pixels connected to the top of the crop.
    hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV)
    pale = ((hsv[..., 2] > 178) & (hsv[..., 1] < 34)).astype(np.uint8)
    n, lab = cv2.connectedComponents(pale[y0:y1, x0:x1])
    keep = [i for i in range(1, n) if (lab == i).sum() > 900]
    fg = (~np.isin(lab, keep)).astype(np.uint8)
    # Keep the subject only: one connected shape, with a one-pixel halo removed.
    n, lab = cv2.connectedComponents(fg)
    fg = (lab == lab[(y1 - y0) // 2, (x1 - x0) // 2]).astype(np.uint8)
    fg = cv2.erode(fg, np.ones((3, 3), np.uint8)).astype(np.float32)

    lum = cv2.cvtColor(rgb, cv2.COLOR_RGB2LAB)[..., 0]
    lum = cv2.createCLAHE(clipLimit=2.2, tileGridSize=(6, 6)).apply(lum)
    crop = lum[y0:y1, x0:x1].astype(np.float32) / 255
    crop = np.clip(crop + 0.9 * (crop - cv2.GaussianBlur(crop, (0, 0), 5)), 0, 1)

    size = (cols, rows)
    fg_s = cv2.resize(fg, size, interpolation=cv2.INTER_AREA)

    def sample(channel):
        """Average over subject pixels only, so the background cannot bleed into the outline."""
        total = cv2.resize(channel.astype(np.float32) * fg, size, interpolation=cv2.INTER_AREA)
        return total / np.maximum(fg_s, 1e-3)

    lum_s = sample(crop)
    sat = sample(hsv[y0:y1, x0:x1, 1])
    val = sample(hsv[y0:y1, x0:x1, 2])
    lens = np.zeros(rgb.shape[:2], np.uint8)
    for part in filter(None, a.lens.split(";")):
        lx0, ly0, lx1, ly1 = box(part)
        cv2.rectangle(lens, (lx0 + 8, ly0), (lx1 - 8, ly1 - 26), 255, -1)
        cv2.ellipse(lens, ((lx0 + lx1) // 2, ly1 - 34), ((lx1 - lx0) // 2, 34), 0, 0, 360, 255, -1)
    lens_s = cv2.resize(lens[y0:y1, x0:x1], size, interpolation=cv2.INTER_AREA) > 127

    ink, ramp = glyph_ramp(bundled_font())
    inside = fg_s >= 0.45
    skin = inside & ~lens_s & (sat > 62) & (val > 70)
    cloth = inside & ~lens_s & ~skin

    def stretch(region, lo, hi):
        """Spread one material over the full tonal range, so each keeps its own detail."""
        if not region.any():  # for example, a photo without sunglasses
            return lum_s
        a_, b_ = np.percentile(lum_s[region], (lo, hi))
        return np.clip((lum_s - a_) / max(b_ - a_, 1e-6), 0, 1)

    tone = np.zeros_like(lum_s)
    tone[skin] = stretch(skin, 3, 96)[skin]
    tone[cloth] = stretch(cloth, 4, 98)[cloth]
    tone[lens_s] = stretch(lens_s, 5, 97)[lens_s]

    def render(invert):
        """One grid of glyphs. Dark theme: light = ink. Light theme: dark = ink."""
        t = tone.copy()
        if invert:
            t = 1 - t
            t[skin] = 0.12 + 0.70 * t[skin]
            t[cloth] = 0.42 + 0.58 * t[cloth]
            t[lens_s] = 0.55 + 0.45 * t[lens_s]
        else:
            t[skin] = 0.16 + 0.84 * t[skin]
            t[cloth] = 0.18 + 0.60 * t[cloth]
            t[lens_s] = 0.45 + 0.55 * t[lens_s]
        return ["".join(ramp[int(np.abs(ink - t[r, c]).argmin())] if inside[r, c] else " "
                        for c in range(cols)) for r in range(rows)]

    # Tone per cell, dark to light: a-f = skin, u-z = cloth and hair, l-n = lens.
    def letter(r, c):
        if not inside[r, c]:
            return " "
        keys = "lmn" if lens_s[r, c] else "abcdef" if skin[r, c] else "uvwxyz"
        return keys[min(len(keys) - 1, int(tone[r, c] * len(keys)))]

    tones = ["".join(letter(r, c) for c in range(cols)) for r in range(rows)]

    out = ROOT / "data" / "portrait.json"
    out.write_text(json.dumps({"cols": cols, "rows": rows, "dark": render(False), "light": render(True), "tones": tones}, indent=0))
    print(f"{out} {cols}x{rows}")


if __name__ == "__main__":
    main()
