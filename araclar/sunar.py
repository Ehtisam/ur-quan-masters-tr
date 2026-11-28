"""Intro title card: IFL "PRESENTS" -> "SUNAR" (base/cutscene/intro/title.ani).

The word is redrawn with Bahnschrift in the same size and spacing, then mapped
to the picture's grey palette. dagit.py points the intro script at the copy.

Usage: python sunar.py
"""

import shutil
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "grafik" / "orijinal" / "base" / "cutscene" / "intro"
DST = ROOT / "tr" / "orijinal" / "base" / "cutscene" / "intro"
TEXT, CAP, TRACK = "SUNAR", 11, 1


def main():
    DST.mkdir(parents=True, exist_ok=True)
    img = Image.open(SRC / "title-001.png")
    a = np.array(img)
    a[142:159, 100:230] = 0                           # old word
    font = ImageFont.truetype("C:/Windows/Fonts/bahnschrift.ttf", 40)
    font.set_variation_by_name("Bold")
    big = Image.new("L", (400, 80), 0)
    d = ImageDraw.Draw(big)
    x = 10
    for ch in TEXT:
        d.text((x, 10), ch, font=font, fill=255)
        x += font.getlength(ch) + TRACK * 40 / CAP
    arr = np.array(big)
    ys, xs = np.where(arr > 20)
    big = big.crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))
    h = CAP
    w = round(big.width * h / big.height * 1.25)   # the original is a wide face
    small = np.array(big.resize((w, h), Image.LANCZOS), dtype=float)
    pal = np.array(img.getpalette()).reshape(-1, 3)[:, 0].astype(float)
    greys = [i for i in range(len(pal)) if i == 0 or pal[i] > 0]
    left = round((113 + 209) / 2 - w / 2)
    for y in range(h):
        for xx in range(w):
            v = small[y, xx]
            if v > 8:
                a[145 + y, left + xx] = min(greys, key=lambda i: abs(pal[i] - v))
    out = Image.fromarray(a, "P")
    out.putpalette(img.getpalette())
    out.save(DST / "title-001.png")
    shutil.copy2(SRC / "title-002.png", DST / "title-002.png")
    shutil.copy2(SRC / "title.ani", DST / "title.ani")
    print("title-001.png: SUNAR")


if __name__ == "__main__":
    main()
