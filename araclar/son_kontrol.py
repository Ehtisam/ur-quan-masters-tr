"""Final consistency check over every translated text file.

1. Structure: same line count, same tag lines, same number of lines under each tag
   as the English source.
2. Characters the game fonts cannot draw (anything outside ASCII + Turkish letters).
3. Quote marks: closing backticks, opening straight quotes.
4. Old or rejected terms that the meaning review replaced (anlam/KARARLAR.md).
5. Lines left in English (identical to the source and made of English words).
6. Numbers with English thousands separators.

Usage: python araclar/son_kontrol.py   (prints a report, changes nothing)
"""

import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TR = ROOT / "tr"

# The game fonts were extended with these letters only (araclar/harfler.py).
ALLOWED = set(chr(c) for c in range(32, 127)) | set("çÇşŞöÖüÜğĞİı")
# The credits font (pt13) already has these in the original game (names in the credits).
ALLOWED |= set("áä")

# (regex, note). Checked case-sensitively unless the pattern says otherwise.
OLD_TERMS = [
    (r"\bÖncü\b|\bÖNCÜ\b|\bÖncü'|\bÖNCÜ'|\bÖncü [A-ZÇŞÖÜĞİa-zçşöüğı]", "Precursor = Öncül (check: 'öncü gözcü' = forward scout is fine)"),
    (r"(?i)bakire", "Shofixti Maidens = Shofixti Kızları"),
    (r"Şan Cihaz", "Glory Device = Zafer Cihazı"),
    (r"Akıllı Çevre|Bilinçli Ortam|Duyarlı Ortam|Duyarlı Birlik|Bilinçli Birlik", "Sentient Milieu = Bilinçli Çevre"),
    (r"(?i)dretnot", "Dreadnought stays Dreadnought"),
    (r"Kapsül Gemi|Kozalak gemi|İHA gemi", "ship class names stay English"),
    (r"(?i)turkuaz sarmal|akua sarmal", "Aqua Helix = Su Sarmalı"),
    (r"Parlayan Asa", "Glowing Rod = Parlayan Çubuk"),
    (r"(?i)yumurta kabu", "Egg Case = yumurta kesesi"),
    (r"Üreteci|Üreteç", "Spawner = Oluşturucu"),
    (r"\bWarp\b|\bwarp\b", "Warp Pod = Büküm Kapsülü"),
    (r"Cruiser", "Earthling Cruiser = Kruvazör"),
    (r"(?i)uysal köle|atıl köle", "fallow slaves = nadasa bırakılmış"),
    (r"İnsna|İNSNA|Hunam", "Hunam = İsnan"),
    (r"Kötü Olanlar", "Evil Ones = Kötüler"),
    (r"Yüce Tünek", "High Perch = Yüksek Tünek"),
    (r"Çekirdek Cephe|Çekirdek yönü cephe", "Coreward Front = Merkez Cephesi"),
    (r"Star Control", "Star Control = Yıldız Kontrolü"),
    (r"Süper Kapışma", "Super Melee = Süper Melee"),
    (r"\bAlfa [A-Z]|\bGama [A-Z]", "star names keep Alpha / Gamma"),
    (r"(?i)mütecaviz|münasebetsiz|bilinçaltı", "wrong-connotation word"),
    (r"(?i)patlayıcı", "Blaster = blaster (check context)"),
    (r"(?i)\bsözde\b", "so-called = '... denen' (keep only where the English doubts it)"),
    (r"(?i)\bebedi\b", "Ultimate = Mutlak/Nihai (Eternal = Ebedi is fine)"),
    (r"Joyous Lifting|Sullen Plummet|Content To Hover|\bSource\b", "Slylandro names are localized"),
    (r"(?i)turp gibi.*Fwiffo", ""),  # placeholder, never matches meaningfully
]

def blocks(lines):
    out, tag = Counter(), None
    for l in lines:
        if l.startswith("#("):
            tag = l
            continue
        out[tag] += 1
    return out

def read(p):
    return p.read_bytes().decode("utf-8").replace("\r\n", "\n").split("\n")

def main():
    files = []
    for tr in sorted(TR.rglob("*.txt")):
        rel = tr.relative_to(TR)
        en = ROOT / rel
        files.append((rel, en if en.exists() else None, tr))

    print("== 1. Structure")
    for rel, en, tr in files:
        if en is None:
            continue
        a, b = read(en), read(tr)
        if len(a) != len(b):
            print(f"  LINES {rel}: en {len(a)} tr {len(b)}")
        ta = [l for l in a if l.startswith("#(")]
        tb = [l for l in b if l.startswith("#(")]
        if ta != tb:
            print(f"  TAGS  {rel}")
        elif blocks(a) != blocks(b):
            print(f"  BLOCK {rel}")

    print("== 2. Characters the fonts cannot draw")
    for rel, en, tr in files:
        for i, l in enumerate(read(tr), 1):
            if l.startswith("#("):
                continue
            bad = sorted(set(c for c in l if c not in ALLOWED and c != "\t"))
            if bad:
                print(f"  {rel}:{i}: {''.join(bad)!r}  {l[:80]}")

    print("== 3. Quotes")
    for rel, en, tr in files:
        for i, l in enumerate(read(tr), 1):
            if l.startswith("#("):
                continue
            if re.search(r"`[^`']*`", l):
                print(f"  closing backtick {rel}:{i}: {l[:90]}")
            if re.search(r"(^|[\s(-])'[A-Za-zÇŞÖÜĞİçşöüğı]", l):
                print(f"  opening straight quote {rel}:{i}: {l[:90]}")

    print("== 4. Old terms")
    for pat, note in OLD_TERMS:
        if not note:
            continue
        rx = re.compile(pat)
        hits = []
        for rel, en, tr in files:
            for i, l in enumerate(read(tr), 1):
                if not l.startswith("#(") and rx.search(l):
                    hits.append(f"    {rel}:{i}: {l.strip()[:100]}")
        if hits:
            print(f"  [{note}] {len(hits)}")
            print("\n".join(hits[:12]))

    print("== 5. Lines still in English")
    eng = re.compile(r"\b(the|and|you|your|with|this|that|have|are|will|from|what)\b", re.I)
    for rel, en, tr in files:
        if en is None:
            continue
        for i, (a, b) in enumerate(zip(read(en), read(tr)), 1):
            if a.startswith("#(") or not b.strip():
                continue
            if b.strip() == a.strip() and len(eng.findall(b)) >= 2:
                print(f"  {rel}:{i}: {b.strip()[:100]}")

    print("== 6. English thousands separators")
    for rel, en, tr in files:
        for i, l in enumerate(read(tr), 1):
            if not l.startswith("#(") and re.search(r"\b\d{1,3},\d{3}\b", l):
                print(f"  {rel}:{i}: {l.strip()[:100]}")

if __name__ == "__main__":
    main()
