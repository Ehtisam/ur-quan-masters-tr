"""Find interface strings whose Turkish text is much wider than the English.

Measures every line of the string tables in pixels with the game's own
fonts (English text with the English font, Turkish text with the Turkish
font) and lists the entries that grew the most. Conversations and planet
reports are left out: the game wraps them.

Usage: python genislik.py [vanilla|megamod] [font]
Output: onizleme/genislik_<build>.tsv
"""

import re
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent

BUILDS = {
    "vanilla": (ROOT / "orijinal/base", ROOT / "tr/orijinal/base", ROOT / "orijinal/base/fonts",
                ROOT / "tr/orijinal/base/fonts"),
    "megamod": (ROOT / "megamod/orijinal/base", ROOT / "megamod/tr/base",
                ROOT / "megamod/orijinal/base/fonts", ROOT / "megamod/tr/base/fonts"),
}
TABLES = ["gamestrings.txt", "ui/setupmenu.txt"]


def parse(path):
    """List of (tag, section, [lines]) in file order."""
    out, section = [], ""
    tag, buf = None, []
    for line in path.read_text(encoding="utf-8").splitlines() + ["#(@@END)"]:
        m = re.match(r"#\((.*?)\)(.*)", line)
        if m:
            if tag is not None:
                while buf and not buf[-1].strip():
                    buf.pop()
                out.append((tag, section, buf))
            tag, buf = m.group(1), []
            note = m.group(2).strip()
            if note.startswith("--"):
                section = note[2:].strip()
        else:
            buf.append(line)
    return out


class Font:
    def __init__(self, folder):
        self.w = {}
        for g in folder.glob("*.png"):
            try:
                self.w[int(g.stem, 16)] = Image.open(g).size[0]
            except ValueError:
                pass
        self.space = self.w.get(0x20, max(2, self.w.get(ord("n"), 4) // 2))

    def width(self, text):
        total, missing = 0, 0
        for ch in text:
            cp = ord(ch)
            if cp == 0x20:
                total += self.space
                continue
            g = self.w.get(cp) or self.w.get(ord(ch.upper())) or self.w.get(ord(ch.lower()))
            if g is None:
                missing += 1
                g = self.w.get(ord("n"), 5)
            total += g + 1
        return max(0, total - 1), missing


def main():
    build = sys.argv[1] if len(sys.argv) > 1 else "vanilla"
    font_name = sys.argv[2] if len(sys.argv) > 2 else "starcon.fon"
    en_root, tr_root, en_fonts, tr_fonts = BUILDS[build]
    fe, ft = Font(en_fonts / font_name), Font(tr_fonts / font_name)
    rows = []
    for table in TABLES:
        en, tr = parse(en_root / table), parse(tr_root / table)
        assert [t for t, _, _ in en] == [t for t, _, _ in tr], table
        for i, ((tag, sec, el), (_, _, tl)) in enumerate(zip(en, tr)):
            for k, (a, b) in enumerate(zip(el, tl)):
                if not a.strip() or a == b:
                    continue
                wa, _ = fe.width(a)
                wb, miss = ft.width(b)
                rows.append((wb - wa, wb / max(wa, 1), table, i, tag, sec, k, wa, wb, miss, a, b))
    rows.sort(key=lambda r: (-r[0]))
    out = ROOT / "onizleme" / f"genislik_{build}.tsv"
    out.parent.mkdir(exist_ok=True)
    with out.open("w", encoding="utf-8") as f:
        f.write("fark\toran\ttablo\tsıra\tetiket\tbölüm\tsatır\ten_px\ttr_px\teksik\tingilizce\ttürkçe\n")
        for r in rows:
            f.write("\t".join(str(round(x, 2)) if isinstance(x, float) else str(x) for x in r) + "\n")
    print(f"{len(rows)} satır -> {out}")


if __name__ == "__main__":
    main()
