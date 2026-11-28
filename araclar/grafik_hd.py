"""Turkish labels on MegaMod's HD pictures, carried over from the SD redraws.

HD interface frames are the SD frames drawn at 4x. For every SD frame that
grafik_mm.py redrew (megamod/grafik/sd) and whose HD frame is exactly 4x the
SD size:
  1. the English letters are found in SD (pixels of the target's erase colours
     inside its box), grown a little and scaled to HD: that area is erased in
     the HD frame and filled from the surrounding pixels (diffusion),
  2. the Turkish letters of the SD redraw are scaled to HD with Scale2x twice
     (smooth diagonals, like the HD fonts) and painted with the colours the HD
     frame used for the same SD colour, so they match the HD art.
HD frames come from mm-0.8.5-hd-content.uqm; output megamod/grafik/hd/mm-hd/...
with the HD .ani copied. Preview: onizleme/grafik_hd/<ani>.png.

Usage: python araclar/grafik_hd.py
"""

import io
import shutil
import zipfile
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

from grafik_hedefler import TARGETS
from yollar import MEGAMOD

ROOT = Path(__file__).resolve().parent.parent
HDPKG = MEGAMOD / "content/addons/mm-0.8.5-hd-content.uqm"
SD_SRC = ROOT / "megamod" / "grafik" / "orijinal"
SD_TR = ROOT / "megamod" / "grafik" / "sd"
OUT = ROOT / "megamod" / "grafik" / "hd"
PREVIEW = ROOT / "onizleme" / "grafik_hd"
K = 4

# SD animation -> HD animation (MegaMod moved some into sub-folders)
HD_ANI = {
    "base/ui/playmenu.ani": "mm-hd/ui/playmenu/playmenu.ani",
    "base/ui/modulesmenu.ani": "mm-hd/ui/modulesmenu/modulesmenu.ani",
    "base/ui/meleemenu.ani": "mm-hd/ui/meleemenu/meleemenu.ani",
    "base/ui/outfitmodules.ani": "mm-hd/ui/outfit/outfitmodules.ani",
    "base/ui/flagshipstatus.ani": "mm-hd/ui/flagshipstatus.ani",
    "base/ui/status.ani": "mm-hd/ui/status.ani",
    "base/ui/activity.ani": "mm-hd/ui/activity.ani",
    "base/lander/lander.ani": "mm-hd/lander/lander.ani",
    "base/nav/orbitenter.ani": "mm-hd/nav/orbitenter.ani",
}


def scale2x(a):
    """EPX / Scale2x on a 2-D integer array."""
    h, w = a.shape
    p = np.pad(a, 1, mode="edge")
    A, B = p[:-2, 1:-1], p[2:, 1:-1]       # up, down
    C, D = p[1:-1, :-2], p[1:-1, 2:]       # left, right
    E = a
    cond = (A != B) & (C != D)
    e0 = np.where(cond & (C == A), C, E)
    e1 = np.where(cond & (A == D), D, E)
    e2 = np.where(cond & (C == B), C, E)
    e3 = np.where(cond & (B == D), D, E)
    out = np.empty((h * 2, w * 2), a.dtype)
    out[0::2, 0::2], out[0::2, 1::2], out[1::2, 0::2], out[1::2, 1::2] = e0, e1, e2, e3
    return out


def inpaint(rgb, hole, iters=400):
    """Fill hole pixels by repeated averaging of their known neighbours."""
    img = rgb.astype(np.float64)
    known = ~hole
    img[hole] = 0
    weight = known.astype(np.float64)
    kernel = np.array([[1, 1, 1], [1, 0, 1], [1, 1, 1]], np.float64)
    for _ in range(iters):
        num = np.stack([ndimage.convolve(img[..., c] * weight, kernel, mode="nearest")
                        for c in range(img.shape[2])], -1)
        den = ndimage.convolve(weight, kernel, mode="nearest")
        upd = hole & (den > 0)
        img[upd] = num[upd] / den[upd][:, None]
        weight = np.where(upd, 1.0, weight)
        if not (hole & (weight == 0)).any() and _ > 60:
            break
    return img


# SD frame -> HD frame where MegaMod reordered the HD play menu. Only frames whose
# English text MegaMod does not cover itself (icon captions are drawn over by the
# game from gamestrings.txt): the red HUMAN / CYBORG words inside the combat icons,
# NO LIMIT, EMPTY SLOT, SAVE GAME, LOAD GAME.
FRAME_MAP = {
    "base/ui/playmenu.ani": {
        "playmenu-031.png": "playmenu-026.png", "playmenu-032.png": "playmenu-027.png",
        "playmenu-033.png": "playmenu-028.png", "playmenu-034.png": "playmenu-029.png",
        "playmenu-059.png": "playmenu-033.png", "playmenu-060.png": "playmenu-034.png",
        "playmenu-061.png": "playmenu-035.png", "playmenu-062.png": "playmenu-036.png",
    },
}


def hot_y(ani_path, fname):
    """Vertical hotspot of a frame in an .ani file (4th number after the name)."""
    for l in Path(ani_path).read_text().splitlines():
        p = l.split()
        if p and p[0] == fname:
            return int(p[4])
    return 0


def best_match(orig, hd_cache, claimed, limit=28.0):
    """Name of the HD frame that is this SD picture at 4x (mean colour difference
    after shrinking it back to SD size), or None when none is close enough."""
    sd = np.array(orig.convert("RGBA")).astype(np.float64)
    w, h = orig.size
    best, best_d = None, limit
    for name, img in hd_cache.items():
        if name in claimed or img.size != (w * K, h * K):
            continue
        small = np.array(img.resize((w, h), Image.BOX)).astype(np.float64)
        vis = (sd[..., 3] > 0) & (small[..., 3] > 0)
        if vis.sum() < 0.3 * w * h:
            continue
        d = np.abs(sd[..., :3][vis] - small[..., :3][vis]).mean()
        if d < best_d:
            best, best_d = name, d
    return best


def sd_frames(ani_rel):
    """frame name -> list of targets (with erase / core / effect indices)."""
    by = {}
    for t in TARGETS.get(ani_rel, []):
        by.setdefault(t["file"], []).append(t)
    return by


def text_indices(t):
    idx = {t["core"]} | {e[-1] for e in t.get("effects", [])}
    if "core_rows" in t:
        idx |= set(t["core_rows"].values())
    return idx


def build(ani_rel, hd_ani, z):
    sd_dir = (SD_TR / ani_rel).parent
    src_dir = (SD_SRC / ani_rel).parent
    hd_dir = hd_ani.rsplit("/", 1)[0]
    if hd_ani not in z.namelist():
        return []
    hd_lines = [l for l in z.read(hd_ani).decode().splitlines() if l.strip()]
    hd_files = [l.split()[0] for l in hd_lines]
    done = []
    pads = {}
    out_dir = OUT / hd_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    hd_cache = {f: Image.open(io.BytesIO(z.read(f"{hd_dir}/{f}"))).convert("RGBA") for f in hd_files}
    claimed = set()
    for fname, ts in sd_frames(ani_rel).items():
        if not (sd_dir / fname).exists() or not (src_dir / fname).exists():
            continue
        orig = Image.open(src_dir / fname)
        tr = Image.open(sd_dir / fname)
        # rows grafik.py added on top / at the bottom: the hotspot moved by the top rows
        top = hot_y(SD_TR / ani_rel, fname) - hot_y(SD_SRC / ani_rel, fname)
        bottom = tr.size[1] - orig.size[1] - top
        if orig.mode != "P" or tr.mode != "P" or orig.size[0] != tr.size[0] or top < 0 or bottom < 0:
            print(f"  {fname}: not a paletted SD frame of the same width, skipped")
            continue
        # the HD frame showing the same picture (MegaMod reordered some HD frames)
        fmap = FRAME_MAP.get(ani_rel)
        hd_name = fmap.get(fname) if fmap is not None else fname
        if hd_name is None:
            continue
        if hd_name not in hd_cache:
            print(f"  {fname}: no HD frame {hd_name}, skipped")
            continue
        claimed.add(hd_name)
        hd_img = hd_cache[hd_name]
        real_h = hd_img.size[1]
        if hd_img.size[0] != orig.size[0] * K or abs(real_h - orig.size[1] * K) > 12:
            print(f"  {fname} -> {hd_name}: HD frame is not 4x SD ({hd_img.size} vs {orig.size}), skipped")
            continue
        if real_h != orig.size[1] * K:            # a few rows more or less at the bottom
            arr = np.array(hd_img)[:orig.size[1] * K]
            extra = orig.size[1] * K - arr.shape[0]
            if extra > 0:                         # repeat the last row, so filling sees no hole
                arr = np.pad(arr, ((0, extra), (0, 0), (0, 0)), mode="edge")
            hd_img = Image.fromarray(arr, "RGBA")
        n = np.array(tr)
        o = np.array(orig)
        fill = n[0, 0]
        o = np.vstack([np.full((top, o.shape[1]), fill, o.dtype), o,
                       np.full((bottom, o.shape[1]), fill, o.dtype)])
        if not (top or bottom) and not (n != o).any():
            continue                              # SD frame was not redrawn (MegaMod has no label there)
        pal = np.array(tr.getpalette()[:768], np.uint8).reshape(-1, 3)
        hd = np.array(hd_img)
        if top or bottom:
            hd = np.vstack([np.zeros((top * K, hd.shape[1], 4), hd.dtype), hd,
                            np.zeros((bottom * K, hd.shape[1], 4), hd.dtype)])
            pads[hd_name] = top * K
        old_sd = np.zeros(o.shape, bool)
        new_sd = np.zeros(o.shape, bool)
        for t in ts:
            if "box" in t:
                x0, y0, x1, y1 = t["box"]
                y0, y1 = y0 + top, y1 + top
            elif "core_rows" in t:                # no box: only the rows the letters use
                rows = sorted(t["core_rows"])
                x0, x1, y0, y1 = 0, o.shape[1] - 1, max(0, rows[0] + top - 3), rows[-1] + top + 1
            else:
                x0, y0, x1, y1 = 0, 0, o.shape[1] - 1, o.shape[0] - 1
            if t.get("grow_top"):
                y0 = 0
            if t.get("grow_bottom"):
                y1 = o.shape[0] - 1
            box = np.zeros(o.shape, bool)
            box[y0:y1 + 1, x0:x1 + 1] = True
            old_sd |= box & np.isin(o, t["erase"])
            new_sd |= box & np.isin(n, list(text_indices(t))) & (n != o)
            new_sd |= box & np.isin(n, list(text_indices(t))) & np.isin(o, t["erase"])
        old_hd = np.kron(ndimage.binary_dilation(old_sd), np.ones((K, K), bool))
        old_hd = ndimage.binary_dilation(old_hd, iterations=1)
        # HD colour for each SD text colour: median of the HD pixels under it
        hd_colour = {}
        for i in np.unique(n[new_sd]):
            under = np.kron(o == i, np.ones((K, K), bool)) & old_hd
            if under.sum() > 4:
                hd_colour[int(i)] = np.median(hd[under][:, :3], axis=0)
            else:
                hd_colour[int(i)] = pal[i].astype(np.float64)
        filled = inpaint(hd.astype(np.float64), old_hd)      # colour and transparency
        rgb = filled[..., :3]
        alpha = np.where(old_hd, np.where(filled[..., 3] < 200, 0, 255), hd[..., 3]).astype(np.uint8)
        # Turkish letters: index map of the text layer, scaled twice with Scale2x
        layer = np.where(new_sd, n.astype(np.int32), -1)
        big = scale2x(scale2x(layer))
        for i, col in hd_colour.items():
            rgb[big == i] = col
        alpha[big >= 0] = 255
        out = np.dstack([np.clip(rgb, 0, 255).astype(np.uint8), alpha])
        img_out = Image.fromarray(out, "RGBA")
        if real_h != orig.size[1] * K and not (top or bottom):   # back to MegaMod's own size
            full = hd_cache[hd_name].copy()
            full.paste(img_out.crop((0, 0, img_out.size[0], min(real_h, img_out.size[1]))), (0, 0))
            img_out = full
        img_out.save(out_dir / hd_name)
        done.append(hd_name)
    # copy the HD .ani and the frames we did not change; taller frames move their hotspot
    lines = []
    for l in hd_lines:
        f, *rest = l.split()
        if not (out_dir / f).exists():
            (out_dir / f).write_bytes(z.read(f"{hd_dir}/{f}"))
        if pads.get(f) and len(rest) >= 4:
            rest[3] = str(int(rest[3]) + pads[f])
        lines.append(" ".join([f] + rest))
    (OUT / hd_ani).write_text("\n".join(lines) + "\n")
    return done


def preview(hd_ani, files, z):
    PREVIEW.mkdir(parents=True, exist_ok=True)
    hd_dir = hd_ani.rsplit("/", 1)[0]
    pairs = []
    for f in files:
        a = Image.open(io.BytesIO(z.read(f"{hd_dir}/{f}"))).convert("RGBA")
        b = Image.open(OUT / hd_dir / f).convert("RGBA")
        s = min(1.0, 600 / a.width)
        a = a.resize((int(a.width * s), int(a.height * s)))
        b = b.resize((int(b.width * s), int(b.height * s)))
        pairs.append((a, b))
    W = max(a.width + b.width + 10 for a, b in pairs)
    H = sum(max(a.height, b.height) + 8 for a, b in pairs)
    sheet = Image.new("RGBA", (W, H), (255, 0, 255, 255))
    y = 0
    for a, b in pairs:
        sheet.alpha_composite(a, (0, y))
        sheet.alpha_composite(b, (a.width + 10, y))
        y += max(a.height, b.height) + 8
    p = PREVIEW / (Path(hd_ani).stem + ".png")
    sheet.save(p)
    return p


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    with zipfile.ZipFile(HDPKG) as z:
        for ani_rel, hd_ani in HD_ANI.items():
            if not (SD_TR / ani_rel).exists():
                continue
            files = build(ani_rel, hd_ani, z)
            if files:
                print(f"{hd_ani}: {len(files)} frames -> {preview(hd_ani, files, z)}")
            else:
                print(f"{hd_ani}: nothing to redraw")


if __name__ == "__main__":
    main()
