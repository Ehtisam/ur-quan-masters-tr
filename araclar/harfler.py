"""Add Turkish letters to every UQM bitmap font.

Each .fon is a directory with one PNG per character, named by the Unicode
code point (00041.png = "A"). New glyphs are built from existing ones:
dots, a dot above, a breve or a cedilla are drawn into the free rows of the
glyph cell. Output: tr/orijinal/base/fonts/<font>.fon (full copy + new
glyphs) and a preview sheet in onizleme/.

Usage: python harfler.py
"""

import shutil
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "orijinal" / "base" / "fonts"
DST = ROOT / "tr" / "orijinal" / "base" / "fonts"
PREVIEW = ROOT / "onizleme"

# new code point -> (base letter, mark)
PLAN = {
    0x00E7: ("c", "cedilla"), 0x00C7: ("C", "cedilla"),
    0x015F: ("s", "cedilla"), 0x015E: ("S", "cedilla"),
    0x00F6: ("o", "dots"), 0x00D6: ("O", "dots"),
    0x00FC: ("u", "dots"), 0x00DC: ("U", "dots"),
    0x011F: ("g", "breve"), 0x011E: ("G", "breve"),
    0x0130: ("I", "dot"),
    0x0131: ("i", "dotless"),
}


def name(cp):
    return f"{cp:05x}.png"


def rows_with_ink(im):
    w, h = im.size
    return [y for y in range(h) if any(im.getpixel((x, y))[3] for x in range(w))]


def cols_with_ink(im):
    w, h = im.size
    return [x for x in range(w) if any(im.getpixel((x, y))[3] for y in range(h))]


def ink_color(im):
    counts = {}
    w, h = im.size
    for y in range(h):
        for x in range(w):
            p = im.getpixel((x, y))
            if p[3]:
                counts[p] = counts.get(p, 0) + 1
    return max(counts, key=counts.get)


def stroke_width(im):
    """Width of the thickest horizontal run of ink, capped at 2."""
    w, h = im.size
    best = 1
    for y in range(h):
        run = 0
        for x in range(w):
            run = run + 1 if im.getpixel((x, y))[3] else 0
            best = max(best, run)
    return 1 if best <= 2 else 2


def put(im, x, y, color):
    w, h = im.size
    if 0 <= x < w and 0 <= y < h:
        im.putpixel((x, y), color)


# Highest row the original glyphs of the current font use. The game clips text
# above it (menus cut off dots drawn in row 0), so marks must not go higher.
FONT_TOP = 0


def mark_row_above(top, needed):
    """Row where a mark of `needed` rows starts, leaving a gap if possible."""
    if top - needed - 1 >= FONT_TOP:
        return top - needed - 1
    if top - needed >= FONT_TOP:
        return top - needed
    return None


def _row(im, y):
    w = im.size[0]
    return [im.getpixel((x, y)) for x in range(w)]


def _set_row(im, y, pixels):
    for x, p in enumerate(pixels):
        im.putpixel((x, y), p)


def make_room_above(im, needed_top, max_cut=3):
    """Shorten the glyph by deleting inner rows so its top moves down to needed_top.

    The baseline stays where it is. Duplicate rows (straight stems) are cut first.
    """
    w, h = im.size
    for _ in range(max_cut):
        rows = rows_with_ink(im)
        top, bottom = rows[0], rows[-1]
        if top >= needed_top or bottom - top < 4:
            break
        inner = list(range(top + 1, bottom))
        mid = (top + bottom) / 2
        dupes = [y for y in inner if _row(im, y) == _row(im, y + 1)]
        pool = dupes or inner
        cut = min(pool, key=lambda y: abs(y - mid))
        for y in range(cut, 0, -1):
            _set_row(im, y, _row(im, y - 1))
        _set_row(im, 0, [(0, 0, 0, 0)] * w)
    return rows_with_ink(im)[0] >= needed_top


def make_room_below(im):
    """Move the whole glyph up one row if there is no free row under it."""
    w, h = im.size
    rows = rows_with_ink(im)
    top, bottom = rows[0], rows[-1]
    if bottom + 1 < h:
        return
    if top > 0:
        for y in range(0, h - 1):
            _set_row(im, y, _row(im, y + 1))
        _set_row(im, h - 1, [(0, 0, 0, 0)] * w)
        return
    # glyph fills the whole cell: cut one inner row and pull the bottom part up
    if bottom - top < 4:
        return
    inner = list(range(top + 1, bottom))
    mid = (top + bottom) / 2
    dupes = [y for y in inner if _row(im, y) == _row(im, y + 1)]
    cut = min(dupes or inner, key=lambda y: abs(y - mid))
    for y in range(cut, h - 1):
        _set_row(im, y, _row(im, y + 1))
    _set_row(im, h - 1, [(0, 0, 0, 0)] * w)


def add_dots(im):
    make_room_above(im, FONT_TOP + 2)
    top = rows_with_ink(im)[0]
    row = mark_row_above(top, 1)
    if row is None:
        return False
    cols = cols_with_ink(im)
    left, right = cols[0], cols[-1]
    span = right - left + 1
    dot_w = 1 if span < 6 else 2
    c = ink_color(im)
    inset = max(0, (span - 2 * dot_w) // 4)
    if row == top - 1:   # no gap: keep the dots off the stems or the letter reads as a plain U/O
        inset = max(inset, 1)
    for d in range(dot_w):
        put(im, left + inset + d, row, c)
        put(im, right - inset - d, row, c)
    return True


def add_dot(im):
    make_room_above(im, FONT_TOP + 2)
    top = rows_with_ink(im)[0]
    row = mark_row_above(top, 1)
    if row is None:
        return False
    # put the dot over the vertical stem only, not over the serifs
    w, h = im.size
    counts = {x: sum(1 for y in range(h) if im.getpixel((x, y))[3]) for x in cols_with_ink(im)}
    tallest = max(counts.values())
    stem = [x for x, n in counts.items() if n == tallest]
    c = ink_color(im)
    for x in stem:
        put(im, x, row, c)
    return True


def add_breve(im):
    make_room_above(im, FONT_TOP + 2)
    top = rows_with_ink(im)[0]
    cols = cols_with_ink(im)
    left, right = cols[0], cols[-1]
    c = ink_color(im)
    row = mark_row_above(top, 2)
    if row is not None and right - left >= 2:
        put(im, left + 0 if right - left < 4 else left + 1, row, c)
        put(im, right if right - left < 4 else right - 1, row, c)
        for x in range(left + 1 if right - left < 4 else left + 2,
                       right if right - left < 4 else right - 1):
            put(im, x, row + 1, c)
        return True
    row = mark_row_above(top, 1)
    if row is None:
        return False
    for x in range(left + 1, right):
        put(im, x, row, c)
    return True


def add_cedilla(im):
    w, h = im.size
    make_room_below(im)
    bottom = rows_with_ink(im)[-1]
    if bottom + 1 >= h:
        return False
    cols = cols_with_ink(im)
    mid = (cols[0] + cols[-1] + 1) // 2
    c = ink_color(im)
    put(im, mid, bottom + 1, c)
    if bottom + 2 < h:
        put(im, mid - 1, bottom + 2, c)
    return True


def make_dotless(im):
    w, h = im.size
    rows = rows_with_ink(im)
    # find the first empty row after the first inked row: everything above it is the dot
    gap = None
    for y in range(rows[0], rows[-1] + 1):
        if y not in rows:
            gap = y
            break
    if gap is None:
        return True  # no dot (small-caps font); keep as is
    for y in range(0, gap):
        for x in range(w):
            im.putpixel((x, y), (0, 0, 0, 0))
    return True


MARKS = {"dots": add_dots, "dot": add_dot, "breve": add_breve,
         "cedilla": add_cedilla, "dotless": make_dotless}


def load(path):
    """Glyph as RGBA where alpha is the ink. Fonts without an alpha channel
    (slides: RGB, pt13/17/45: L) are white ink on black; their brightness
    becomes the alpha. Returns (image, original mode or None)."""
    im = Image.open(path)
    if im.mode in ("RGB", "L"):
        lum = im.convert("L")
        return Image.merge("RGBA", (lum, lum, lum, lum)), im.mode
    return im.convert("RGBA"), None


def store(im, mode, path):
    """Save in the base glyph's own kind of PNG."""
    if mode:
        black = Image.new("RGBA", im.size, (0, 0, 0, 255))
        Image.alpha_composite(black, im).convert(mode).save(path)
    else:
        im.save(path)


def build_font(font_dir):
    global FONT_TOP
    tops = []
    for g in font_dir.glob("*.png"):
        if not 0x21 <= int(g.stem, 16) <= 0x7E:   # odd symbols such as the infinity sign sit higher
            continue
        r = rows_with_ink(load(g)[0])
        if r:
            tops.append(r[0])
    FONT_TOP = min(tops) if tops else 0
    out_dir = DST / font_dir.name
    if out_dir.exists():
        shutil.rmtree(out_dir)
    shutil.copytree(font_dir, out_dir)
    made, skipped = [], []
    for cp, (base, mark) in PLAN.items():
        base_file = font_dir / name(ord(base))
        if not base_file.exists() or (out_dir / name(cp)).exists():
            continue
        im, mode = load(base_file)
        if not rows_with_ink(im):
            continue
        ok = MARKS[mark](im)
        if not ok:
            skipped.append(chr(cp))
            im, mode = load(base_file)               # plain copy is better than nothing
        store(im, mode, out_dir / name(cp))
        made.append(chr(cp))
    return made, skipped


def preview(font_dir, text, scale=4):
    glyphs = []
    for ch in text:
        f = font_dir / name(ord(ch))
        if f.exists():
            glyphs.append(Image.open(f).convert("RGBA"))
        elif ch == " ":
            glyphs.append(Image.new("RGBA", (3, 1)))
    if not glyphs:
        return None
    h = max(g.size[1] for g in glyphs)
    w = sum(g.size[0] + 1 for g in glyphs)
    sheet = Image.new("RGBA", (w, h), (20, 20, 40, 255))
    x = 0
    for g in glyphs:
        sheet.alpha_composite(g, (x, 0))
        x += g.size[0] + 1
    return sheet.resize((w * scale, h * scale), Image.NEAREST)


if __name__ == "__main__":
    DST.mkdir(parents=True, exist_ok=True)
    PREVIEW.mkdir(exist_ok=True)
    sample = "Çağrı şöyle: İğne ılık ÖZÜ Şu ÇIĞ güç"
    sheets = []
    for font_dir in sorted(p for p in SRC.iterdir() if p.suffix == ".fon"):
        made, skipped = build_font(font_dir)
        note = f" (yer yok, işaretsiz: {''.join(skipped)})" if skipped else ""
        print(f"{font_dir.name}: {''.join(made) or '-'}{note}")
        s = preview(DST / font_dir.name, sample)
        if s:
            sheets.append((font_dir.name, s))
    total_h = sum(s.size[1] + 8 for _, s in sheets)
    total_w = max(s.size[0] for _, s in sheets)
    board = Image.new("RGBA", (total_w, total_h), (0, 0, 0, 255))
    y = 0
    for _, s in sheets:
        board.alpha_composite(s, (0, y))
        y += s.size[1] + 8
    board.save(PREVIEW / "harfler.png")
    print("önizleme:", PREVIEW / "harfler.png")
