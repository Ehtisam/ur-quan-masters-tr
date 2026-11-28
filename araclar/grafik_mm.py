"""Redraw the Turkish interface labels on MegaMod's SD pictures.

Runs grafik.py's redraw on MegaMod's own images (its .ani files and frames
differ from vanilla): sources are extracted to megamod/grafik/orijinal/base/...,
output goes to megamod/grafik/sd/base/... (packed into automods-sd by
paketle_mm.py). Targets whose frame no longer exists in MegaMod are skipped.

Usage: python araclar/grafik_mm.py
"""

import zipfile
from pathlib import Path

import grafik
from grafik_hedefler import TARGETS
from yollar import MEGAMOD

ROOT = Path(__file__).resolve().parent.parent
PKG = MEGAMOD / "content/packages/mm-0.8.5-content.uqm"
SRC = ROOT / "megamod" / "grafik" / "orijinal"
DST = ROOT / "megamod" / "grafik" / "sd"


def extract(ani_rel):
    folder = ani_rel.rsplit("/", 1)[0] + "/"
    with zipfile.ZipFile(PKG) as z:
        names = [n for n in z.namelist() if n.startswith(folder) and n[len(folder):]
                 and "/" not in n[len(folder):]]
        for n in names:
            out = SRC / n
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_bytes(z.read(n))
    return (SRC / ani_rel).exists()


def has_label(folder, ani_rel, t):
    """False when MegaMod's frame no longer has the English label (it draws text itself)."""
    import numpy as np
    from PIL import Image
    img = Image.open(folder / t["file"])
    if img.mode != "P":
        return True
    arr = np.array(img)
    t2 = dict(t, _dir=ani_rel.rsplit("/", 1)[0])
    try:
        grafik.redraw(arr.copy(), t2)
        return True
    except ValueError:
        print(f"  {t['file']}: no English label in MegaMod's frame, skipped")
        return False


def main():
    grafik.SRC = SRC
    grafik.DST = DST
    grafik.PREVIEW = ROOT / "onizleme" / "grafik_mm_sd"
    for ani_rel, targets in TARGETS.items():
        if not extract(ani_rel):
            print(f"{ani_rel}: not in MegaMod, skipped")
            continue
        folder = SRC / ani_rel.rsplit("/", 1)[0]
        frames = {l.split()[0] for l in (SRC / ani_rel).read_text().splitlines() if l.strip()}
        keep = [dict(t) for t in targets if (folder / t["file"]).exists() and t["file"] in frames]
        for t in keep:                        # MegaMod writes FUEL / CREW itself over the panel
            if t["file"] == "flagshipstatus-000.png" and t["text"] in ("YAKIT", "EKİP"):
                t["text"] = " "
        keep = [t for t in keep if has_label(folder, ani_rel, t)]
        skipped = len(targets) - len(keep)
        if not keep:
            print(f"{ani_rel}: no frames left, skipped")
            continue
        while True:                               # drop frames whose label MegaMod removed
            try:
                files = grafik.build(Path(ani_rel), [dict(t) for t in keep])
                break
            except ValueError as e:
                bad = str(e).split(":")[0]
                print(f"  {bad}: no English label in MegaMod's frame, skipped")
                keep = [t for t in keep if t["file"] != bad]
                skipped += 1
        if not keep:
            continue
        prev = grafik.preview(Path(ani_rel), files)
        print(f"{ani_rel}: {len(files)} frames redrawn, {skipped} targets skipped -> {prev}")


if __name__ == "__main__":
    main()
