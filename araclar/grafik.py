"""Redraw the English text baked into UQM interface images in Turkish.

Source images: grafik/orijinal/base/... (copied from the content package).
Output: tr/orijinal/base/... (picked up by paketle.py; the .ani files there get
a GFXRES entry in turkce.rmp).

Every label is redrawn from scratch: the old text pixels (given palette
indices) are erased, the Turkish text is rendered with one of the game's
bitmap fonts that already has Turkish letters (tr/orijinal/base/fonts), and
the label's look (highlight, shadow, outline) is rebuilt with the same palette
indices. Images stay paletted so the game's colour maps still work.

Usage: python grafik.py            -> all targets
       python grafik.py playmenu   -> only animations whose name contains it
"""

import shutil
import sys
from collections import Counter
from pathlib import Path

import numpy as np
from PIL import Image

import grafik_fontlar
from grafik_hedefler import TARGETS

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "grafik" / "orijinal"
DST = ROOT / "tr" / "orijinal"
FONTS = ROOT / "tr" / "orijinal" / "base" / "fonts"
PREVIEW = ROOT / "onizleme" / "grafik"

class GameFont:
    """A game .fon (one PNG per character) from tr/orijinal/base/fonts."""

    def __init__(self, name):
        self.name, self.cache = name, {}
        a = self.glyph("A")
        r = np.where(a.any(1))[0]
        self.top, self.bot = int(r.min()), int(r.max())

    def glyph(self, ch):
        if ch not in self.cache:
            p = FONTS / f"{self.name}.fon" / f"{ord(ch):05x}.png"
            if not p.exists():
                if ch == " ":
                    a = self.glyph("A")
                    self.cache[ch] = np.zeros((a.shape[0], max(2, a.shape[1] // 2)), bool)
                    return self.cache[ch]
                raise KeyError(f"{self.name} yazı tipinde {ch!r} yok")
            self.cache[ch] = np.array(Image.open(p).convert("RGBA"))[:, :, 3] > 0
        return self.cache[ch]

    def body_rows(self):
        return self.top, self.bot


_fonts = {}


def get_font(name):
    if name not in _fonts:
        _fonts[name] = grafik_fontlar.get(name[1:]) if name.startswith("@") else GameFont(name)
    return _fonts[name]


def text_mask(text, font, sp):
    cells = [font.glyph(c) for c in text]
    h = max(c.shape[0] for c in cells)
    parts = []
    for i, c in enumerate(cells):
        cc = np.zeros((h, c.shape[1]), bool)
        cc[: c.shape[0]] = c
        parts.append(cc)
        if i < len(cells) - 1:
            parts.append(np.zeros((h, sp), bool))
    m = np.hstack(parts)
    cols = np.where(m.any(0))[0]
    if not len(cols):                             # a space line in vertical text
        return m[:, :1]
    return m[:, cols.min(): cols.max() + 1]


def shift(m, dx, dy):
    out = np.zeros_like(m)
    h, w = m.shape
    ys, xs = np.where(m)
    ys2, xs2 = ys + dy, xs + dx
    ok = (ys2 >= 0) & (ys2 < h) & (xs2 >= 0) & (xs2 < w)
    out[ys2[ok], xs2[ok]] = True
    return out


def effect_mask(core, eff):
    kind = eff[0]
    if kind == "shift":                       # ("shift", dx, dy, idx)
        return shift(core, eff[1], eff[2]) & ~core
    if kind == "outline4":                    # ("outline4", idx)
        m = shift(core, 1, 0) | shift(core, -1, 0) | shift(core, 0, 1) | shift(core, 0, -1)
        return m & ~core
    if kind == "corners":                     # soft pixel in the inner corner of round letters
        r, l, d, u = shift(core, -1, 0), shift(core, 1, 0), shift(core, 0, -1), shift(core, 0, 1)
        m = (r & d) | (l & d) | (r & u) | (l & u)
        diag = shift(core, -1, -1) | shift(core, 1, -1) | shift(core, -1, 1) | shift(core, 1, 1)
        return m & ~core & ~diag
    if kind == "ring":                        # ("ring", n, idx): n-th 4-neighbour ring (glow)
        def grow(m):
            return m | shift(m, 1, 0) | shift(m, -1, 0) | shift(m, 0, 1) | shift(m, 0, -1)
        inner = core
        for _ in range(eff[1] - 1):
            inner = grow(inner)
        return grow(inner) & ~inner
    if kind == "outline8":
        m = np.zeros_like(core)
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                m |= shift(core, dx, dy)
        return m & ~core
    raise ValueError(kind)


def redraw(arr, t):
    """Redraw one label inside arr (2-D palette index array). Returns (arr, pad_top)."""
    x0, y0, x1, y1 = t.get("box", (0, 0, arr.shape[1], arr.shape[0]))
    region = arr[y0:y1, x0:x1]
    label_idx = t["erase"]
    lab = np.isin(region, label_idx)
    if not lab.any():
        raise ValueError(f"{t['file']}: etiket pikseli bulunamadı")
    core_idx = t["core"]
    ys, xs = np.where(lab)
    cys, _ = np.where(region == core_idx)
    lx0, lx1 = xs.min(), xs.max()
    bottom = t.get("bottom", cys.max())
    bg = t.get("bg")
    if bg is None:
        others = region[~lab]
        bg = Counter(others.tolist()).most_common(1)[0][0] if others.size else 0
    region = region.copy()
    if t.get("bg_from"):
        src = np.array(Image.open(SRC / t["_dir"] / t["bg_from"]))
        region[lab] = src[y0:y1, x0:x1][lab]
    elif bg == "row":                             # dithered background: copy the nearest
        orig = region.copy()                      # pixel of the same parity in the row
        for y, x in zip(*np.where(lab)):
            for k in range(2, region.shape[1], 2):
                for xx in (x - k, x + k):
                    if 0 <= xx < region.shape[1] and not lab[y, xx]:
                        region[y, x] = orig[y, xx]
                        break
                else:
                    continue
                break
    else:
        region[lab] = bg
    if t.get("bg_rows"):                          # stripes behind the text: refill per row
        for r, v in t["bg_rows"].items():
            rr = r - y0
            if 0 <= rr < region.shape[0]:
                region[rr][lab[rr]] = v
    if not "".join(t["text"] if isinstance(t["text"], list) else [t["text"]]).strip():
        full = arr.copy()                         # erase only: the game writes this label
        full[y0:y1, x0:x1] = region
        return full, 0

    font = get_font(t["font"])
    sp = t.get("sp", getattr(font, "sp", 1))
    btop, bbot = font.body_rows()
    lines = t["text"] if isinstance(t["text"], list) else [t["text"]]
    pitch = t.get("pitch", "auto")
    if t.get("vertical"):                         # one letter per line
        lines = list(lines[0])
    if "top" in t and pitch != "auto":            # anchor the first line body top instead
        bottom = t["top"] + (len(lines) - 1) * pitch + (bbot - btop)
    masks = [text_mask(line, font, sp) for line in lines]
    placed = []                                   # (mask, top_y, left_x) in region coords
    below_top = None                              # top row (with marks) of the line below
    for k in range(len(lines) - 1, -1, -1):
        m = masks[k]
        rows_used = np.where(m.any(1))[0]
        if not len(rows_used):
            rows_used = np.array([btop, bbot])
        above, under = btop - rows_used.min(), rows_used.max() - bbot
        if k == len(lines) - 1:
            body_bottom = bottom
        elif pitch == "auto":
            body_bottom = below_top - 1 - t.get("gap", 1) - max(0, under)
        else:
            body_bottom = bottom - (len(lines) - 1 - k) * pitch
        top = body_bottom - bbot
        below_top = body_bottom - (bbot - btop) - max(0, above)
        align = t.get("align", "center")
        if align == "center":
            cx = t.get("cx", (lx0 + lx1) / 2)
            left = int(round(cx - (m.shape[1] - 1) / 2))
        elif align == "left":
            left = t.get("left", lx0)
        else:
            left = t.get("right", lx1) - m.shape[1] + 1
        placed.append((m, top, left))
    placed.reverse()
    if "top" in t and pitch == "auto":           # first line's body top goes to t["top"]
        d = t["top"] - (placed[0][1] + btop)
        placed = [(m, top + d, left) for m, top, left in placed]

    effects = t.get("effects", [])
    margin = 1
    min_top = min(top + int(np.where(m.any(1))[0].min()) for m, top, _ in placed if m.any()) - margin
    pad = max(0, -(y0 + min_top)) if t.get("grow_top") else 0
    if pad:
        arr = np.vstack([np.full((pad, arr.shape[1]), t.get("pad_idx", 0), arr.dtype), arr])
        y0 += pad
        y1 += pad
    max_bot = max(top + int(np.where(m.any(1))[0].max()) for m, top, _ in placed if m.any()) + margin
    padb = max(0, y0 + max_bot - arr.shape[0] + 1) if t.get("grow_bottom") else 0
    if padb:
        arr = np.vstack([arr, np.full((padb, arr.shape[1]), t.get("pad_idx", 0), arr.dtype)])
    full = arr.copy()
    full[y0:y1, x0:x1] = region
    H, W = full.shape
    canvas = np.zeros((H, W), bool)
    for m, top, left in placed:
        gy, gx = y0 + top, x0 + left
        ys, xs = np.where(m)
        ys, xs = ys + gy, xs + gx
        if t.get("clip"):                         # overlay frames: marks outside are dropped
            ok = (ys >= 0) & (ys < H) & (xs >= 0) & (xs < W)
            ys, xs = ys[ok], xs[ok]
        if not len(ys):
            continue
        if ys.min() < 0 or xs.min() < 0 or xs.max() >= W or ys.max() >= H:
            raise ValueError(f"{t['file']}: {lines} sığmıyor (x {xs.min()}..{xs.max()} / {W}, "
                             f"y {ys.min()}..{ys.max()} / {H})")
        if t.get("limit_x"):
            a, b = t["limit_x"]
            if xs.min() < a or xs.max() > b:
                raise ValueError(f"{t['file']}: {lines} alana sığmıyor (x {xs.min()}..{xs.max()}, sınır {a}..{b})")
        canvas[ys, xs] = True
    keep = np.ones_like(canvas)
    if t.get("paint_box"):                        # never paint outside this box (frames)
        a, b, c, d = t["paint_box"]
        keep[:] = False
        keep[b + pad:d + pad, a:c] = True
        canvas &= keep
    for eff in effects:
        full[effect_mask(canvas, eff) & keep] = eff[-1]
    full[canvas] = core_idx
    if t.get("core_rows"):                       # colour gradient: one index per row
        rows = sorted(t["core_rows"])
        for r in np.unique(np.where(canvas)[0]):
            near = min(rows, key=lambda k: abs(k - (r - pad)))
            full[r][canvas[r]] = t["core_rows"][near]
    for extra in t.get("then", []):              # e.g. a second colour on the top rows
        extra(full, canvas)
    return full, pad


def save_png(src_img, arr, path):
    out = Image.fromarray(arr.astype(np.uint8), "P")
    out.putpalette(src_img.getpalette())
    path.parent.mkdir(parents=True, exist_ok=True)
    kw = {}
    if "transparency" in src_img.info:
        kw["transparency"] = src_img.info["transparency"]
    out.save(path, **kw)


def build(ani_rel, targets):
    src_ani = SRC / ani_rel
    folder = src_ani.parent
    lines = [l for l in src_ani.read_text().splitlines() if l.strip()]
    by_file = {}
    for t in targets:
        t["_dir"] = str(ani_rel.parent)
        by_file.setdefault(t["file"], []).append(t)
    pads = {}
    for fname, ts in by_file.items():
        img = Image.open(folder / fname)
        colors = None
        if img.mode == "P":
            arr = np.array(img)
        else:                                     # true-colour frame: work on a colour index map
            rgba = np.array(img.convert("RGBA"))
            colors, inv = np.unique(rgba.reshape(-1, 4), axis=0, return_inverse=True)
            colors = [tuple(int(v) for v in c) for c in colors]
            arr = inv.reshape(rgba.shape[:2]).astype(np.int32)

            def idx(v):
                if not isinstance(v, tuple):
                    return v
                v = v if len(v) == 4 else v + (255,)
                if v not in colors:
                    colors.append(v)
                return colors.index(v)

            for t in ts:
                for k in ("erase",):
                    t[k] = [idx(v) for v in t[k]]
                for k in ("core", "bg", "pad_idx"):
                    if k in t:
                        t[k] = idx(t[k])
                t["effects"] = [e[:-1] + (idx(e[-1]),) for e in t.get("effects", [])]
                if "core_rows" in t:
                    t["core_rows"] = {r: idx(v) for r, v in t["core_rows"].items()}
        total = 0
        for t in ts:
            arr, pad = redraw(arr, t)
            total += pad
            for t2 in ts:                         # later boxes move down with the padding
                if t2 is not t and "box" in t2 and pad:
                    a, b, c, d = t2["box"]
                    t2["box"] = (a, b + pad, c, d + pad)
        pads[fname] = total
        out_path = DST / ani_rel.parent / fname
        if colors is None:
            save_png(img, arr, out_path)
        else:
            out = np.array(colors, dtype=np.uint8)[arr]
            out_path.parent.mkdir(parents=True, exist_ok=True)
            Image.fromarray(out, "RGBA").convert(img.mode).save(out_path)
    out_lines = []
    for l in lines:
        f, *rest = l.split()
        if f not in by_file:
            dst = DST / ani_rel.parent / f
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(folder / f, dst)
        if pads.get(f):
            rest[3] = str(int(rest[3]) + pads[f])
        out_lines.append(" ".join([f] + rest))
    (DST / ani_rel).write_text("\n".join(out_lines) + "\n")
    return by_file.keys()


def preview(ani_rel, files):
    PREVIEW.mkdir(parents=True, exist_ok=True)
    pairs = []
    for f in files:
        a = Image.open(SRC / ani_rel.parent / f).convert("RGBA")
        b = Image.open(DST / ani_rel.parent / f).convert("RGBA")
        pairs.append((a, b))
    k = 3
    W = max(a.width + b.width + 6 for a, b in pairs) * k
    H = sum(max(a.height, b.height) * k + 6 for a, b in pairs)
    sheet = Image.new("RGBA", (W, H), (255, 0, 255, 255))
    y = 0
    for a, b in pairs:
        sheet.paste(a.resize((a.width * k, a.height * k), Image.NEAREST), (0, y), a.resize((a.width * k, a.height * k), Image.NEAREST))
        bb = b.resize((b.width * k, b.height * k), Image.NEAREST)
        sheet.paste(bb, ((a.width + 6) * k, y), bb)
        y += max(a.height, b.height) * k + 6
    out = PREVIEW / (ani_rel.stem + ".png")
    sheet.save(out)
    return out


def main():
    only = sys.argv[1:]
    for ani_rel, targets in TARGETS.items():
        if only and not any(o in ani_rel for o in only):
            continue
        files = build(Path(ani_rel), [dict(t) for t in targets])
        print(f"{ani_rel}: {len(files)} kare yeniden çizildi -> {preview(Path(ani_rel), files)}")


if __name__ == "__main__":
    main()
