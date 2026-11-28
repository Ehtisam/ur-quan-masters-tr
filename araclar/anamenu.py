"""Turkish main menu (base/ui/newgame.ani).

newgame-000 is the menu picture with the five entries in grey; newgame-001..005
are the white versions drawn over it when an entry is selected. The English
text is located with the white frames, removed from the picture by
interpolating each row between the nearest untouched pixels (keeps the dark
box's scanlines), and the Turkish entries are drawn with Candara Bold,
squeezed horizontally to match the narrow original lettering.

Usage: python anamenu.py
"""

from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "grafik" / "orijinal" / "base" / "ui"
DST = ROOT / "tr" / "orijinal" / "base" / "ui"
FONT = "C:/Windows/Fonts/Candarab.ttf"
SIZE, SQUEEZE, TRACK = 28, 0.78, -1

ENTRIES = ["Yeni Oyun", "Oyun Yükle", "Süper Melee!", "Ayarlar", "Çıkış"]


def render(text):
    """White-on-black antialiased word, squeezed; returns float alpha (0..1)."""
    font = ImageFont.truetype(FONT, SIZE)
    w = int(font.getlength(text)) + 20
    im = Image.new("L", (w, SIZE * 2), 0)
    d = ImageDraw.Draw(im)
    x = 4
    for ch in text:                                  # manual tracking
        d.text((x, SIZE // 2), ch, font=font, fill=255)
        x += font.getlength(ch) + TRACK
    im = im.resize((max(1, int(im.width * SQUEEZE)), im.height), Image.LANCZOS)
    a = np.array(im, dtype=float) / 255
    ys, xs = np.where(a > 0.05)
    a = a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    cap = ImageFont.truetype(FONT, SIZE).getbbox("H")
    return a, ys.min() - (SIZE // 2 + cap[1])         # offset of the ink top below the cap top


def main():
    ani = (SRC / "newgame.ani").read_text().split("\n")
    lines = [l.split() for l in ani if l.strip()]
    base = np.array(Image.open(SRC / "newgame-000.png").convert("RGB"), dtype=float)
    mask = np.zeros(base.shape[:2], bool)
    new_lines = [lines[0]]
    words = []
    for (f, tr, cm, hx, hy), text in zip(lines[1:], ENTRIES):
        hl = np.array(Image.open(SRC / f).convert("L"))
        x0, y0 = -int(hx), -int(hy)
        ink = hl > 24
        ys, xs = np.where(ink)
        m = np.zeros_like(mask)
        m[y0 + ys, x0 + xs] = True
        mask |= m
        cx = x0 + (xs.min() + xs.max()) / 2
        cap_top = y0 + ys.min()
        words.append((f, tr, cm, text, cx, cap_top, hl.shape))
    # grow the mask by one pixel for the soft edge
    grown = mask.copy()
    grown[1:] |= mask[:-1]; grown[:-1] |= mask[1:]; grown[:, 1:] |= mask[:, :-1]; grown[:, :-1] |= mask[:, 1:]
    text_grey = np.median(base[mask & (base.mean(2) > base[mask].mean(1).mean())], axis=0)
    # erase: average of a row interpolation and a column interpolation that only
    # uses rows of the same scanline parity
    horiz = base.copy()
    for y in np.unique(np.where(grown)[0]):
        good, bad = np.where(~grown[y])[0], np.where(grown[y])[0]
        for c in range(3):
            horiz[y, bad, c] = np.interp(bad, good, base[y, good, c])
    vert = base.copy()
    for x in np.unique(np.where(grown)[1]):
        for par in (0, 1):
            col = grown[par::2, x]
            good, bad = np.where(~col)[0], np.where(col)[0]
            if not len(bad):
                continue
            for c in range(3):
                vals = base[par::2, x, c]
                vert[par::2, x, c][bad] = np.interp(bad, good, vals[good])
    out = base.copy()
    out[grown] = (horiz[grown] + vert[grown]) / 2
    # draw Turkish entries
    for f, tr, cm, text, cx, cap_top, shape in words:
        a, off = render(text)
        h, w = a.shape
        left = int(round(cx - w / 2))
        top = cap_top + off
        region = out[top:top + h, left:left + w]
        region[:] = region * (1 - a[..., None]) + text_grey * a[..., None]
        # highlight frame: white on black, same placement
        pad = 2
        frame = np.zeros((h + 2 * pad, w + 2 * pad), float)
        frame[pad:pad + h, pad:pad + w] = a * 255
        Image.fromarray(np.repeat(frame[..., None], 3, 2).astype(np.uint8), "RGB").save(DST / f)
        new_lines.append([f, tr, cm, str(-(left - pad)), str(-(top - pad))])
    DST.mkdir(parents=True, exist_ok=True)
    Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGB").save(DST / "newgame-000.png")
    (DST / "newgame.ani").write_text("\n".join(" ".join(l) for l in new_lines) + "\n")
    print("ana menü yazıldı:", ", ".join(ENTRIES), "| yazı rengi", text_grey.round())


if __name__ == "__main__":
    main()
