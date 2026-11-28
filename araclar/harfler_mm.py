"""Add Turkish letters to the MegaMod fonts (SD and HD).

MegaMod fonts come in two kinds:
- 1-bit glyphs with a transparent background (most SD fonts): handled by the
  original harfler.py functions, unchanged.
- 8-bit grayscale glyphs, black = background, brightness = ink (all HD fonts,
  SD slab and computer). These are anti-aliased and drawn at up to 4x size, so
  marks are taken from the font itself:
    dot (İ, ö, ü)   the dot of the font's own "i" (or its period)
    ı               "i" with its dot removed
    breve (ğ)       an arc drawn with the dot's thickness
    cedilla (ç, ş)  the font's own comma, scaled to the free space under
                    the letter
  When there is no room above a capital, the letter is squashed vertically
  (smooth resize, baseline kept) to make room; the glyph cell size never
  changes.

Output: megamod/tr/base/fonts/<font>.fon and megamod/tr/mm-hd/fonts/<font>.fon
(full copies with the new glyphs) and a preview, onizleme/harfler_mm.png.

Usage: python araclar/harfler_mm.py
"""

import shutil
from collections import deque
from pathlib import Path

from PIL import Image, ImageDraw

import harfler

ROOT = Path(__file__).resolve().parent.parent
MM = ROOT / "megamod" / "orijinal"
OUT = ROOT / "megamod" / "tr"
PREVIEW = ROOT / "onizleme"
INK = 48          # brightness above which a pixel counts as ink
PLAN = harfler.PLAN


def name(cp):
    return f"{cp:05x}.png"


# ---------------------------------------------------------------- grayscale helpers

def mask(im):
    w, h = im.size
    px = im.load()
    return [[px[x, y] > INK for x in range(w)] for y in range(h)]


def bbox(m):
    ys = [y for y, row in enumerate(m) if any(row)]
    xs = [x for x in range(len(m[0])) if any(row[x] for row in m)]
    if not ys:
        return None
    return xs[0], ys[0], xs[-1], ys[-1]


def components(m):
    h, w = len(m), len(m[0])
    seen = [[False] * w for _ in range(h)]
    comps = []
    for y in range(h):
        for x in range(w):
            if m[y][x] and not seen[y][x]:
                q, pts = deque([(x, y)]), []
                seen[y][x] = True
                while q:
                    cx, cy = q.popleft()
                    pts.append((cx, cy))
                    for dx in (-1, 0, 1):
                        for dy in (-1, 0, 1):
                            nx, ny = cx + dx, cy + dy
                            if 0 <= nx < w and 0 <= ny < h and m[ny][nx] and not seen[ny][nx]:
                                seen[ny][nx] = True
                                q.append((nx, ny))
                comps.append(pts)
    return comps


def patch(im, pts):
    """Crop the pixels of a component (other pixels black)."""
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    x0, y0, x1, y1 = min(xs), min(ys), max(xs), max(ys)
    # include the anti-aliased halo around the component
    x0, y0 = max(0, x0 - 1), max(0, y0 - 1)
    x1, y1 = min(im.size[0] - 1, x1 + 1), min(im.size[1] - 1, y1 + 1)
    out = Image.new("L", (x1 - x0 + 1, y1 - y0 + 1), 0)
    src, dst = im.load(), out.load()
    keep = set(pts)
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            near = any((x + dx, y + dy) in keep for dx in (-1, 0, 1) for dy in (-1, 0, 1))
            if near:
                dst[x - x0, y - y0] = src[x, y]
    return out


def paste_max(dst, src, x, y):
    d, s = dst.load(), src.load()
    for yy in range(src.size[1]):
        for xx in range(src.size[0]):
            tx, ty = x + xx, y + yy
            if 0 <= tx < dst.size[0] and 0 <= ty < dst.size[1]:
                d[tx, ty] = max(d[tx, ty], s[xx, yy])


def squash(im, top_needed=None, bottom_limit=None):
    """Shrink the ink vertically so it starts at top_needed / ends at bottom_limit.

    Small (pixel) glyphs lose inner rows, straight-stem duplicates first, so
    they stay sharp; large anti-aliased glyphs are resized smoothly.
    """
    b = bbox(mask(im))
    x0, y0, x1, y1 = b
    ny0 = max(y0, top_needed) if top_needed is not None else y0
    ny1 = min(y1, bottom_limit) if bottom_limit is not None else y1
    if (ny0, ny1) == (y0, y1) or ny1 - ny0 < 3:
        return im
    w, h = im.size
    band = im.crop((0, y0, w, y1 + 1))
    if h < 24:
        rows = [list(band.crop((0, y, w, y + 1)).getdata()) for y in range(band.size[1])]
        while len(rows) > ny1 - ny0 + 1 and len(rows) > 3:
            mid = len(rows) / 2
            dupes = [i for i in range(1, len(rows) - 1) if rows[i] == rows[i + 1]]
            cut = min(dupes or range(1, len(rows) - 1), key=lambda i: abs(i - mid))
            del rows[cut]
        band = Image.new("L", (w, len(rows)), 0)
        band.putdata([p for r in rows for p in r])
    else:
        band = band.resize((w, ny1 - ny0 + 1), Image.LANCZOS)
    out = Image.new("L", im.size, 0)
    out.paste(band, (0, ny0 if top_needed is not None else ny1 - band.size[1] + 1))
    return out


class Marks:
    """Dot, comma and stroke thickness taken from one grayscale font."""

    def __init__(self, font_dir):
        self.dir = font_dir
        self.dot = None
        self.comma = None
        i_file = font_dir / name(ord("i"))
        if i_file.exists():
            im = Image.open(i_file).convert("L")
            comps = components(mask(im))
            if len(comps) >= 2:
                comps.sort(key=lambda c: min(p[1] for p in c))
                self.dot = patch(im, comps[0])
                self.dot_bottom = max(p[1] for p in comps[0])
        if self.dot is None:
            p_file = font_dir / name(ord("."))
            if p_file.exists():
                im = Image.open(p_file).convert("L")
                comps = components(mask(im))
                if comps:
                    self.dot = patch(im, max(comps, key=len))
        c_file = font_dir / name(ord(","))
        cc, plain = font_dir / name(0xE7), font_dir / name(ord("c"))
        if cc.exists() and plain.exists():
            # the font already has its own ç: take its cedilla (the ink below the c)
            im_cc = Image.open(cc).convert("L")
            b = bbox(mask(Image.open(plain).convert("L")))
            if b:
                low = im_cc.crop((0, b[3] + 1, im_cc.size[0], im_cc.size[1]))
                lb = bbox(mask(low))
                if lb:
                    self.comma = low.crop((lb[0], lb[1], lb[2] + 1, lb[3] + 1))
        if self.comma is None and c_file.exists():
            im = Image.open(c_file).convert("L")
            comps = components(mask(im))
            if comps:
                self.comma = patch(im, max(comps, key=len))
        if self.dot is None:
            self.dot = Image.new("L", (3, 3), 255)
        tops = []
        for g in font_dir.glob("*.png"):
            if 0x21 <= int(g.stem, 16) <= 0x7E:
                b = bbox(mask(Image.open(g).convert("L")))
                if b:
                    tops.append(b[1])
        self.font_top = min(tops) if tops else 0
        self.gap = max(1, self.dot.size[1] // 3)
        self.bright = 255

    # each returns the new glyph or None when there is no way to fit the mark
    def above(self, im, mark_h):
        """Make room above the ink for a mark of mark_h rows; return (im, mark_y)."""
        b = bbox(mask(im))
        need = mark_h + self.gap
        if b[1] - need < self.font_top:
            im = squash(im, top_needed=self.font_top + need)
            b = bbox(mask(im))
            if b[1] - need < self.font_top:
                return None, None
        return im, b[1] - self.gap - mark_h

    def dots(self, im):
        d = self.dot
        im, y = self.above(im, d.size[1])
        if im is None:
            return None
        x0, _, x1, _ = bbox(mask(im))
        span = x1 - x0 + 1
        inset = max(0, (span - 2 * d.size[0]) // 5)
        paste_max(im, d, x0 + inset, y)
        paste_max(im, d, x1 - inset - d.size[0] + 1, y)
        return im

    def one_dot(self, im):
        d = self.dot
        im, y = self.above(im, d.size[1])
        if im is None:
            return None
        x0, _, x1, _ = bbox(mask(im))
        paste_max(im, d, (x0 + x1 + 1 - d.size[0]) // 2, y)
        return im

    def breve(self, im):
        x0, _, x1, _ = bbox(mask(im))
        span = x1 - x0 + 1
        bw = max(3, round(span * 0.55))
        bh = max(2, min(round(self.dot.size[1] * 1.2), round(bw * 0.5)))
        t = max(1, min(round(min(self.dot.size) * 0.55), bh // 2, bw // 5))   # thin stroke
        im, y = self.above(im, bh)
        if im is None:
            return None
        x0, _, x1, _ = bbox(mask(im))
        span = x1 - x0 + 1
        k = 8                                          # supersampling
        W, H, T = bw * k, bh * k, t * k
        big = Image.new("L", (W, H), 0)
        # lower half of an ellipse whose top edge is the top of the mark
        ImageDraw.Draw(big).arc((T // 2, -H + T // 2, W - 1 - T // 2, H - 1 - T // 2),
                                0, 180, fill=self.bright, width=T)
        arc = big.resize((bw, bh), Image.LANCZOS)
        paste_max(im, arc, x0 + (span - bw) // 2, y)
        return im

    def drawn_comma(self, height):
        """A cedilla hook for fonts without a comma: short stem, then a curve to the left."""
        t = max(1, round(min(self.dot.size) * 0.5))
        k = 8
        W, H, T = max(2, height) * k, max(2, height) * k, t * k
        big = Image.new("L", (W, H), 0)
        d = ImageDraw.Draw(big)
        d.line((W // 2, 0, W // 2, H // 3), fill=self.bright, width=T)
        d.arc((-W // 2 + T // 2, H // 3 - H // 3, W // 2 + W // 2 - T // 2 - 1, H - 1), 270, 90 + 60,
              fill=self.bright, width=T)
        out = big.resize((max(2, height), max(2, height)), Image.LANCZOS)
        b = bbox(mask(out))
        return out.crop((b[0], b[1], b[2] + 1, b[3] + 1)) if b else out

    def cedilla(self, im):
        h = im.size[1]
        b = bbox(mask(im))
        if self.comma is None:
            self.comma = self.drawn_comma(max(2, round((b[3] - b[1] + 1) * 0.35)))
        room = h - 1 - b[3]
        want = max(2, min(self.comma.size[1], round((b[3] - b[1] + 1) * 0.45)))
        if room < want:
            im = squash(im, bottom_limit=h - 1 - want)
            b = bbox(mask(im))
            room = h - 1 - b[3]
        if room < 2:
            return None
        overlap = max(1, min(self.dot.size) // 3)      # touch the letter
        ch = min(want, room + overlap)
        scale = ch / self.comma.size[1]
        cw = max(1, round(self.comma.size[0] * scale))
        c = self.comma.resize((cw, ch), Image.LANCZOS)
        x0, _, x1, _ = b
        paste_max(im, c, (x0 + x1 + 1 - cw) // 2, b[3] + 1 - overlap)
        return im

    def dotless(self, im):
        comps = components(mask(im))
        if len(comps) < 2:
            return im
        comps.sort(key=lambda c: min(p[1] for p in c))
        px = im.load()
        for x, y in comps[0]:
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    if 0 <= x + dx < im.size[0] and 0 <= y + dy < im.size[1]:
                        px[x + dx, y + dy] = 0
        # clear the halo left above the stem
        stem_top = min(p[1] for p in comps[1])
        for y in range(0, max(0, stem_top - 1)):
            for x in range(im.size[0]):
                px[x, y] = 0
        return im


def build(src_dir, out_dir):
    """Per glyph: 1-bit glyphs go through the original harfler.py marks,
    grayscale ones (L / LA) through the Marks above."""
    if out_dir.exists():
        shutil.rmtree(out_dir)
    shutil.copytree(src_dir, out_dir)
    if not list(src_dir.glob("*.png")):
        return [], []
    marks = Marks(src_dir)
    harfler.FONT_TOP = marks.font_top
    made, skipped = [], []
    for cp, (base, kind) in PLAN.items():
        if (out_dir / name(cp)).exists():
            continue
        base_file = src_dir / name(ord(base))
        if not base_file.exists():
            continue
        src = Image.open(base_file)
        im = luminance(src)                      # ink = bright, whatever the PNG mode
        if bbox(mask(im)) is None:
            continue
        if im.size[1] < 24:
            # SD pixel glyph: the original 1-pixel marks of harfler.py
            alpha = im.point(lambda v: 255 if v > INK else 0)
            rgba = Image.merge("RGBA", (im, im, im, alpha))
            ok = harfler.MARKS[kind](rgba)
            new = Image.composite(rgba.getchannel("R"), Image.new("L", im.size, 0), rgba.getchannel("A"))
        else:
            fn = {"dots": marks.dots, "dot": marks.one_dot, "breve": marks.breve,
                  "cedilla": marks.cedilla, "dotless": marks.dotless}[kind]
            new = fn(im.copy())
            ok = new is not None
        if not ok:
            skipped.append(chr(cp))
            new = im
        save_like(new, src, out_dir / name(cp))
        made.append(chr(cp))
    return made, skipped


def luminance(src):
    """Glyph as 8-bit brightness; transparent pixels count as background."""
    if src.mode in ("RGBA", "LA", "PA") or "transparency" in src.info:
        rgba = src.convert("RGBA")
        l = rgba.convert("L")
        return Image.composite(l, Image.new("L", l.size, 0), rgba.getchannel("A"))
    return src.convert("L")


def save_like(new, src, path):
    """Save in the same kind of PNG as the base glyph."""
    if src.mode == "1":
        out = new.point(lambda v: 255 if v > INK else 0).convert("1")
        if "transparency" in src.info:
            out.save(path, transparency=0)
        else:
            out.save(path)
    elif src.mode == "LA":
        Image.merge("LA", (new, new.point(lambda v: 255 if v > 0 else 0))).save(path)
    elif src.mode in ("RGBA", "P"):
        Image.merge("RGBA", (new, new, new, new.point(lambda v: 255 if v > INK else 0))).save(path)
    else:
        new.save(path)


def preview(font_dir, text, scale):
    glyphs = []
    for ch in text:
        f = font_dir / name(ord(ch))
        if f.exists():
            g = Image.open(f)
            g = g.convert("L") if g.mode == "L" else g.convert("RGBA").getchannel("A")
            glyphs.append(g)
        elif ch == " " and glyphs:
            glyphs.append(Image.new("L", (max(2, glyphs[-1].size[0] // 2), 1)))
    if not glyphs:
        return None
    h = max(g.size[1] for g in glyphs)
    w = sum(g.size[0] + 1 for g in glyphs)
    sheet = Image.new("L", (w, h), 30)
    x = 0
    for g in glyphs:
        sheet.paste(g, (x, 0))
        x += g.size[0] + 1
    return sheet.resize((w * scale, h * scale), Image.NEAREST)


def main():
    PREVIEW.mkdir(exist_ok=True)
    sample = "ÇĞİÖŞÜ çğıöşü Çağrı şöyle: İğne ılık ÖZÜ Şu ÇIĞ güç"
    for sub, scale in (("base/fonts", 3), ("mm-hd/fonts", 1)):
        sheets = []
        for src in sorted(p for p in (MM / sub).iterdir() if p.suffix == ".fon"):
            made, skipped = build(src, OUT / sub / src.name)
            note = f" (no room, plain: {''.join(skipped)})" if skipped else ""
            print(f"{sub}/{src.name}: {''.join(made) or '-'}{note}")
            s = preview(OUT / sub / src.name, sample, scale)
            if s:
                sheets.append(s)
        W = max(s.size[0] for s in sheets)
        H = sum(s.size[1] + 6 for s in sheets)
        board = Image.new("L", (W, H), 0)
        y = 0
        for s in sheets:
            board.paste(s, (0, y))
            y += s.size[1] + 6
        board.save(PREVIEW / f"harfler_mm_{sub.split('/')[0]}.png")


if __name__ == "__main__":
    main()
