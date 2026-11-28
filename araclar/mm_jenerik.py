"""MegaMod credits roll and joystick letters in Turkish.

Uses the caption table of jenerik.py plus the captions MegaMod added (its own
crew, the HD-mod crew and Project 6014). People's names stay.

Usage: python araclar/mm_jenerik.py
"""

from pathlib import Path

import jenerik

ROOT = Path(__file__).resolve().parent.parent
MM = ROOT / "megamod" / "orijinal"
OUT = ROOT / "megamod" / "tr"

EXTRA = {
    "The Ur-Quan Masters MegaMod": "The Ur-Quan Masters MegaMod",
    "The Ur-Quan Masters HD-Mod": "The Ur-Quan Masters HD-Mod",
    "17 C PROJECT COORDINATION": "17 C PROJE KOORDİNASYONU",
    "17 C PROJECT COORDINATORS": "17 C PROJE KOORDİNATÖRLERİ",
    "17 C ART": "17 C ÇİZİM",
    "17 C MUSIC": "17 C MÜZİK",
    "17 C ADDITIONAL WRITING": "17 C EK METİNLER",
    "17 C AUDIO ENGINEERING": "17 C SES MÜHENDİSLİĞİ",
    "17 C PROGRAMMING": "17 C PROGRAMLAMA",
    "17 C QUALITY ASSURANCE": "17 C KALİTE KONTROL",
    "17 C TRAILER MUSIC": "17 C FRAGMAN MÜZİĞİ",
    "17 C NEW VOICE ACTING": "17 C YENİ SESLENDİRMELER",
    "17 C TOUCH-UPS - CORRECTIONS": "17 C RÖTUŞLAR - DÜZELTMELER",
    "GOODIES BY PROJECT 6014 CREW": "PROJECT 6014 EKİBİNDEN KATKILAR",
    "& Kevin Page": "ve Kevin Page",
    "Lance Meibos (Utwig)": "Lance Meibos (Utwig)",
    "Andy Krieg (Mycon additions)": "Andy Krieg (Mycon eklemeleri)",
    # MegaMod changed the spacing of these two
    "13 C The Ur-Quan Masters port": "13 C The Ur-Quan Masters uyarlaması",
    "Alex Bennett\tStarbase": "Alex Bennett\tYıldız Üssü",
}


def convert(rel, table):
    src = MM / rel
    dst = OUT / rel
    text = src.read_bytes().decode("utf-8")
    nl = "\r\n" if "\r\n" in text else "\n"
    lines = text.split(nl)
    used = set()
    for i, line in enumerate(lines):
        if line.startswith("#("):
            continue
        key = line.rstrip(" ")
        if line in table or key in table:
            new = table.get(line, table.get(key))
            lines[i] = new + line[len(key):] if line not in table else new
            used.add(line)
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_bytes(nl.join(lines).encode("utf-8"))
    missing = [k for k in table if k not in used and k.rstrip(" ") not in {u.rstrip(" ") for u in used}]
    print(f"{rel}: {len(used)} lines translated" + (f", not in this file: {missing}" if missing else ""))


if __name__ == "__main__":
    convert("base/cutscene/credits/credits.txt", {**jenerik.CREDITS, **EXTRA})
    convert("base/ui/joyalpha.txt", jenerik.JOY)
