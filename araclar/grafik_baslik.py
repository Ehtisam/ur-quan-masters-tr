"""Title pictures of MegaMod in Turkish (SD and HD).

- cutscene/logo: the animated IFL logo, PRESENTS -> SUNAR (16 frames: fade-in
  and the shine sweep) and the sparkle frames, moved from the last S to the
  last R.
- cutscene/intro/title-001 (HD; SD reuses the vanilla Turkish card): SUNAR.
- cutscene/gameover/gameover-000: GAME OVER -> OYUN BİTTİ.
- cutscene/reload/reload-000: RELOADING . . . -> YENİDEN YÜKLENİYOR . . .
- ui/border/border-000 (SD), ui/custom-border/border-000 (HD): CAPTAIN tab ->
  KAPTAN, copied from our redrawn status panel.

New letters are rendered with a system font (Bahnschrift Bold, Impact) or a
game font with Turkish letters, at the size of the English word, and get their
colours from the English word: each new pixel takes the colour of the nearest
letter pixel of the English word in the same row, at the same relative
position, so gradients and the moving shine survive.

Output: megamod/grafik/sd/base/... and megamod/grafik/hd/mm-hd/...
Usage: python araclar/grafik_baslik.py
"""

import io
import shutil
import zipfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage
from yollar import MEGAMOD

ROOT = Path(__file__).resolve().parent.parent
SDPKG = MEGAMOD / "content/packages/mm-0.8.5-content.uqm"
HDPKG = MEGAMOD / "content/addons/mm-0.8.5-hd-content.uqm"
OUT_SD = ROOT / "megamod" / "grafik" / "sd"
OUT_HD = ROOT / "megamod" / "grafik" / "hd"
FONTS_TR = ROOT / "megamod" / "tr"
BAHN = "C:/Windows/Fonts/bahnschrift.ttf"
IMPACT = "C:/Windows/Fonts/impact.ttf"


def load(z, name):
    return Image.open(io.BytesIO(z.read(name))).convert("RGBA")


def save(img, out_root, name):
    p = out_root / name
    p.parent.mkdir(parents=True, exist_ok=True)
    img.save(p)


# ------------------------------------------------------------------ rendering

def render_ttf(text, path, height, width=None, bold=False, spacing=0.0):
    """Anti-aliased mask (0..1) of the text, ink exactly `height` rows high
    (capital height; marks above capitals are added on top) and `width` wide."""
    S = 160
    font = ImageFont.truetype(path, S)
    if bold:
        try:
            font.set_variation_by_name("Bold")
        except Exception:
            pass
    big = Image.new("L", (S * (len(text) + 2), S * 3), 0)
    d = ImageDraw.Draw(big)
    x = S // 2
    for ch in text:
        d.text((x, S), ch, font=font, fill=255)
        x += font.getlength(ch) + spacing * S
    a = np.array(big)
    # capital height from a plain capital, so dots above İ do not shrink the word
    cap = Image.new("L", (S * 2, S * 3), 0)
    ImageDraw.Draw(cap).text((S // 2, S), "E", font=font, fill=255)
    cy = np.where(np.array(cap).any(1))[0]
    cap_top, cap_bot = cy[0], cy[-1]
    ys, xs = np.where(a > 0)
    top = min(ys.min(), cap_top)
    crop = big.crop((xs.min(), top, xs.max() + 1, max(ys.max(), cap_bot) + 1))
    scale = height / (cap_bot - cap_top + 1)
    h = round(crop.height * scale)
    w = round(crop.width * scale) if width is None else width
    m = np.array(crop.resize((max(1, w), max(1, h)), Image.LANCZOS)).astype(np.float64) / 255
    return m, round((cap_top - top) * scale)      # mask, rows above the capital line


def render_fon(text, font_dir, gap):
    """Mask of the text drawn with a game .fon (one PNG per character)."""
    glyphs = []
    for ch in text:
        f = font_dir / f"{ord(ch):05x}.png"
        g = Image.open(f) if f.exists() else Image.open(font_dir / "00020.png")
        g = g.convert("RGBA")
        lum = np.array(g.convert("L")).astype(np.float64) / 255
        alpha = np.array(g.getchannel("A")).astype(np.float64) / 255
        glyphs.append(lum * alpha)
    h = max(g.shape[0] for g in glyphs)
    w = sum(g.shape[1] + gap for g in glyphs) - gap
    m = np.zeros((h, w))
    x = 0
    for g in glyphs:
        m[:g.shape[0], x:x + g.shape[1]] = np.maximum(m[:g.shape[0], x:x + g.shape[1]], g)
        x += g.shape[1] + gap
    return m


def colour_from(src, src_mask, new_mask, nx0, ny0, sx0, sw, nw, interior):
    """Colour every new letter pixel from the English letters (see module doc)."""
    h, w = new_mask.shape
    out = np.zeros((h, w, 3))
    rows = {}
    for y in range(h):
        sy = ny0 + y
        for dy in (0, -1, 1, -2, 2, -3, 3):
            yy = sy + dy
            if 0 <= yy < src.shape[0]:
                xs = np.where(interior[yy])[0]
                if len(xs):
                    rows[y] = (yy, xs)
                    break
    for y in range(h):
        if y not in rows:
            continue
        yy, xs = rows[y]
        for x in np.where(new_mask[y] > 0.02)[0]:
            target = sx0 + (x / max(1, nw - 1)) * (sw - 1)
            k = xs[np.argmin(np.abs(xs - target))]
            out[y, x] = src[yy, k, :3]
    return out


def colour_rows(src, interior, mask, nx0, ny0, W, nw):
    """Logo letters: each row gets the English word's median letter colour of that row;
    where the English word shines at the same relative position, the shine is copied."""
    h, w = mask.shape
    lum = src[..., :3].max(2)
    out = np.zeros((h, w, 3))
    for y in range(h):
        sy = min(src.shape[0] - 1, ny0 + y)
        xs = np.where(interior[sy])[0]
        if not len(xs):
            continue
        base = np.median(src[sy, xs, :3], axis=0)
        bl = np.median(lum[sy, xs])
        out[y] = base
        for x in np.where(mask[y] > 0.02)[0]:
            t = (x / max(1, nw - 1)) * (W - 1)
            k = xs[np.argmin(np.abs(xs - t))]
            if abs(k - t) <= 3 and lum[sy, k] > bl * 1.35:
                out[y, x] = src[sy, k, :3]
    return out


def place(canvas, mask, colours, x0, y0, shadow=None):
    """Composite letters (and an optional dark shadow mask) onto an RGBA array."""
    H, W = canvas.shape[:2]
    if y0 < 0:                                     # clip to the picture
        mask, colours = mask[-y0:], colours[-y0:]
        shadow = (shadow[0][-y0:], shadow[1]) if shadow is not None else None
        y0 = 0
    h = min(mask.shape[0], H - y0)
    w = min(mask.shape[1], W - x0)
    mask, colours = mask[:h, :w], colours[:h, :w]
    if shadow is not None:
        shadow = (shadow[0][:h, :w], shadow[1])
    region = canvas[y0:y0 + h, x0:x0 + w].astype(np.float64)
    if shadow is not None:
        sm, scol = shadow
        a = sm[..., None]
        region[..., :3] = region[..., :3] * (1 - a) + scol * a
        region[..., 3] = np.maximum(region[..., 3], sm * 255)
    a = mask[..., None]
    region[..., :3] = region[..., :3] * (1 - a) + colours * a
    region[..., 3] = np.maximum(region[..., 3], mask * 255)
    canvas[y0:y0 + h, x0:x0 + w] = np.clip(region, 0, 255)


# ------------------------------------------------------------------ logo

LOGO_WORDS = ["logo-012a.png", "logo-012b.png", "logo-013a.png", "logo-013b.png", "logo-014a.png",
              "logo-014b.png"] + [f"logo-{i:03d}.png" for i in range(19, 29)]


def logo(z, prefix, out_root, k):
    folder = f"{prefix}cutscene/logo/"
    ani = z.read(folder + "logo.ani").decode().splitlines()
    hot = {l.split()[0]: [int(v) for v in l.split()[1:]] for l in ani if l.strip()}
    base = load(z, folder + "logo-028.png")
    H, W = base.size[1], base.size[0]
    alpha = np.array(base)[..., 3] > 0
    ys, xs = np.where(alpha)
    cap_h = ys.max() - ys.min() + 1
    word_w = round(W * 5 / 8 * 1.02)
    mask, above = render_ttf("SUNAR", BAHN, cap_h - k, width=word_w, bold=True, spacing=0.06)
    mh, mw = mask.shape
    nx0 = (W - mw) // 2
    ny0 = ys.min()
    if k == 1:
        mask = (mask > 0.45).astype(np.float64)
    sh = np.zeros_like(mask)
    sh[k:, k:] = mask[:-k or None, :-k or None] if k else mask
    sh = np.clip(sh - mask, 0, 1)
    last_r_x = None
    frames = {}
    for f in LOGO_WORDS:
        src = np.array(load(z, folder + f)).astype(np.float64)
        lum = src[..., :3].max(2)
        txt = src[..., 3] > 0
        interior = txt & (lum >= np.percentile(lum[txt], 35))
        cols = colour_rows(src, interior, mask, nx0, ny0, W, mw)
        dark = src[..., :3][txt & (lum <= np.percentile(lum[txt], 15))]
        scol = dark.mean(0) if len(dark) else np.array([20, 0, 0])
        canvas = np.zeros((H, W, 4))
        place(canvas, mask, cols, nx0, ny0, shadow=(sh, scol))
        img = Image.fromarray(canvas.astype(np.uint8), "RGBA")
        save(img, out_root, folder + f)
        frames[f] = img
    # the R of SUNAR in canvas coordinates
    col_ink = np.where(mask.any(0))[0]
    gaps = np.where(np.diff(col_ink) > 1)[0]
    last_r_x = nx0 + (col_ink[gaps[-1] + 1] if len(gaps) else col_ink[0])
    # sparkle frames: the last letter with the original star on top
    s_frame = load(z, folder + "logo-030.png")
    s_x = hot["logo-030.png"][2] - hot["logo-028.png"][2]       # negative hotspots
    s_y = hot["logo-030.png"][3] - hot["logo-028.png"][3]
    shift = -(last_r_x - (-s_x))                                  # move left/right with the letter
    for f in ("logo-030.png", "logo-031.png", "logo-032.png"):
        orig = np.array(load(z, folder + f)).astype(np.float64)
        under = np.zeros_like(orig)
        bx, by = -s_x, -s_y
        b = np.array(load(z, folder + "logo-028.png")).astype(np.float64)
        hh, ww = orig.shape[:2]
        sub = b[max(0, by):by + hh, bx:bx + ww]
        under[max(0, -by):max(0, -by) + sub.shape[0], :sub.shape[1]] = sub
        star = (orig[..., :3].min(2) > 150) & (orig[..., 3] > 0)
        if k > 1:
            star = ndimage.binary_dilation(star, iterations=1) & (orig[..., 3] > 0) & (orig[..., :3].max(2) > 150)
        new = np.array(frames["logo-028.png"]).astype(np.float64)
        rx = last_r_x
        letter = np.zeros_like(orig)
        sub2 = new[max(0, by):by + hh, rx:rx + ww]
        letter[max(0, -by):max(0, -by) + sub2.shape[0], :sub2.shape[1]] = sub2
        letter[star] = orig[star]
        save(Image.fromarray(letter.astype(np.uint8), "RGBA"), out_root, folder + f)
    # the ani: sparkle frames follow the R
    lines = []
    for l in ani:
        if not l.strip():
            continue
        p = l.split()
        if p[0] in ("logo-029.png", "logo-030.png", "logo-031.png", "logo-032.png"):
            p[3] = str(int(p[3]) + shift)
        lines.append(" ".join(p))
    (out_root / folder / "logo.ani").write_text("\n".join(lines) + "\n")
    for l in lines:
        f = l.split()[0]
        if not (out_root / folder / f).exists():
            (out_root / folder / f).write_bytes(z.read(folder + f))
    print(f"{folder}: SUNAR in {len(frames)} frames, sparkle moved by {shift}")


# ------------------------------------------------------------------ black-background words

def replace_word(z, name, out_root, box, text, font, bold=False, spacing=0.0, fit_w=None, ani=None, smooth=True):
    img = load(z, name)
    a = np.array(img).astype(np.float64)
    x0, y0, x1, y1 = box
    lum = a[..., :3].max(2)
    region = np.zeros(lum.shape, bool)
    region[y0:y1 + 1, x0:x1 + 1] = True
    txt = region & (lum > 30)
    interior = txt & (lum >= np.percentile(lum[txt], 30))
    cap = y1 - y0 + 1
    width = fit_w if fit_w else None
    mask, above = render_ttf(text, font, cap, width=width, bold=bold, spacing=spacing)
    mh, mw = mask.shape
    nx0 = (x0 + x1 + 1 - mw) // 2
    ny0 = y0 - above
    cols = colour_rows(a, interior, mask, nx0, y0 - above, x1 - x0 + 1, mw) if smooth         else colour_from(a, txt, mask, nx0, y0 - above, x0, x1 - x0 + 1, mw, interior)
    # rows above the capital line (dots) take the colour of the top row
    for y in range(above):
        cols[y] = cols[above] if above < mh else cols[y]
    a[ndimage.binary_dilation(txt, iterations=2)] = [0, 0, 0, 255]
    place(a, mask, cols, nx0, ny0)
    save(Image.fromarray(a.astype(np.uint8), "RGBA").convert("RGB"), out_root, name)
    if ani:
        copy_ani(z, ani, out_root)
    print(f"{name}: {text}")


def replace_small(z, name, out_root, box, text, font_dir, gap, ani=None):
    img = load(z, name)
    a = np.array(img).astype(np.float64)
    x0, y0, x1, y1 = box
    lum = a[..., :3].max(2)
    region = np.zeros(lum.shape, bool)
    region[y0:y1 + 1, x0:x1 + 1] = True
    txt = region & (lum > 30)
    colour = np.median(a[txt][:, :3], axis=0)
    a[ndimage.binary_dilation(txt, iterations=1)] = [0, 0, 0, 255]
    m = render_fon(text, font_dir, gap)
    ys = np.where(m.any(1))[0]
    m = m[ys[0]:ys[-1] + 1]
    mh, mw = m.shape
    nx0 = (x0 + x1 + 1 - mw) // 2
    ny0 = y1 + 1 - mh
    place(a, m, np.broadcast_to(colour, m.shape + (3,)).copy(), nx0, ny0)
    save(Image.fromarray(a.astype(np.uint8), "RGBA").convert("RGB"), out_root, name)
    if ani:
        copy_ani(z, ani, out_root)
    print(f"{name}: {text}")


def copy_ani(z, ani, out_root):
    folder = ani.rsplit("/", 1)[0] + "/"
    text = z.read(ani).decode()
    (out_root / ani).parent.mkdir(parents=True, exist_ok=True)
    (out_root / ani).write_text(text)
    for l in text.splitlines():
        if l.strip():
            f = l.split()[0]
            if not (out_root / folder / f).exists():
                (out_root / folder / f).write_bytes(z.read(folder + f))


# ------------------------------------------------------------------ CAPTAIN tab

def captain_tab(z, border_name, out_root, status_src, status_tr, band, search):
    """Find the CAPTAIN word of the status panel inside the border and copy KAPTAN over it."""
    border = np.array(load(z, border_name)).astype(np.int64)
    src = np.array(status_src.convert("RGBA")).astype(np.int64)
    new = np.array(status_tr.convert("RGBA")).astype(np.int64)
    bx0, by0, bx1, by1 = band
    tpl = src[by0:by1 + 1, bx0:bx1 + 1, :3]
    sx0, sy0, sx1, sy1 = search
    best, pos = None, None
    th, tw = tpl.shape[:2]
    for y in range(sy0, sy1 - th + 2):
        for x in range(sx0, sx1 - tw + 2):
            d = np.abs(border[y:y + th, x:x + tw, :3] - tpl).mean()
            if best is None or d < best:
                best, pos = d, (x, y)
    x, y = pos
    border[y:y + th, x:x + tw] = new[by0:by1 + 1, bx0:bx1 + 1]
    save(Image.fromarray(border.astype(np.uint8), "RGBA"), out_root, border_name)
    print(f"{border_name}: KAPTAN at {pos} (match {best:.1f})")


def main():
    for d in (OUT_SD / "base" / "cutscene", OUT_HD / "mm-hd" / "cutscene"):
        if d.exists():
            shutil.rmtree(d)
    with zipfile.ZipFile(SDPKG) as sd, zipfile.ZipFile(HDPKG) as hd:
        logo(sd, "base/", OUT_SD, 1)
        logo(hd, "mm-hd/", OUT_HD, 4)
        # title card: SD = our vanilla card (the picture is identical), HD redrawn
        van = ROOT / "tr" / "orijinal" / "base" / "cutscene" / "intro"
        dst = OUT_SD / "base" / "cutscene" / "intro"
        dst.mkdir(parents=True, exist_ok=True)
        for f in ("title-001.png", "title-002.png", "title.ani"):
            shutil.copy2(van / f, dst / f)
        replace_word(hd, "mm-hd/cutscene/intro/title-001.png", OUT_HD, (404, 611, 879, 670), "SUNAR",
                     BAHN, bold=True, spacing=0.08, ani="mm-hd/cutscene/intro/title.ani")
        replace_word(sd, "base/cutscene/gameover/gameover-000.png", OUT_SD, (32, 20, 287, 53), "OYUN BİTTİ",
                     IMPACT, fit_w=256, ani="base/cutscene/gameover/gameover.ani")
        replace_word(hd, "mm-hd/cutscene/gameover/gameover-000.png", OUT_HD, (130, 79, 1148, 213), "OYUN BİTTİ",
                     IMPACT, fit_w=1019, ani="mm-hd/cutscene/gameover/gameover.ani")
        replace_small(sd, "base/cutscene/reload/reload-000.png", OUT_SD, (110, 150, 210, 158),
                      "YENİDEN YÜKLENİYOR . . .", FONTS_TR / "base/fonts/starcon.fon", 1,
                      ani="base/cutscene/reload/reload.ani")
        replace_small(hd, "mm-hd/cutscene/reload/reload-000.png", OUT_HD, (440, 600, 840, 634),
                      "YENİDEN YÜKLENİYOR . . .", FONTS_TR / "mm-hd/fonts/starcon.fon", 4,
                      ani="mm-hd/cutscene/reload/reload.ani")
        sd_src = ROOT / "megamod/grafik/orijinal/base/ui/flagshipstatus-000.png"
        sd_tr = ROOT / "megamod/grafik/sd/base/ui/flagshipstatus-000.png"
        captain_tab(sd, "base/ui/border/border-000.png", OUT_SD, Image.open(sd_src), Image.open(sd_tr),
                    (2, 2, 61, 13), (236, 0, 319, 16))
        hd_src = load(hd, "mm-hd/ui/flagshipstatus-000.png")
        hd_tr = Image.open(ROOT / "megamod/grafik/hd/mm-hd/ui/flagshipstatus-000.png")
        captain_tab(hd, "mm-hd/ui/custom-border/border-000.png", OUT_HD, hd_src, hd_tr,
                    (8, 8, 247, 55), (944, 0, 1279, 64))
        copy_ani(sd, "base/ui/border/border.ani", OUT_SD)
        copy_ani(hd, "mm-hd/ui/custom-border/custom-border.ani", OUT_HD)


if __name__ == "__main__":
    main()
