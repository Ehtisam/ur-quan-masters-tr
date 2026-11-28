"""Style pass: give Ilwrath speech its Title Case back.

In English every word of an Ilwrath line starts with a capital letter
("We Eagerly Await Your Next Vile Commandments."). The translation lost this.
This script capitalizes the first letter of every word in the Ilwrath lines
(tags in upper case; player lines have lower-case tags and are left alone).

- Turkish casing: i -> İ, ı -> I.
- Only the first letter of a word changes, so suffixes after an apostrophe stay
  lower case (Ilwrath'lar, Thraddash'lara) and "44'ü" is untouched.
- The first word of a line follows the English line: the English capitalizes
  continuation lines too, except a few ("and Flung The Fatty Loops"), so the
  first word is lower case only where the English line starts lower case.
  (Fixed 2026-11-28; the first run kept every lower-case first word, and the
  42 wrong lines were corrected by the voice review fixes.)

It prints the fixes as (IL, line, old, new) tuples; with --yaz it appends them
to anlam/duzeltmeler.py, then run python araclar/anlam_duzelt.py.
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REL = "orijinal/base/comm/ilwrath/ilwrath.txt"
LEAD = "`'\"([.-"


def tr_upper(ch):
    return {"i": "İ", "ı": "I"}.get(ch, ch.upper())


def cap_word(word):
    j = 0
    while j < len(word) and word[j] in LEAD:
        j += 1
    if j < len(word) and word[j].isalpha() and word[j].islower():
        return word[:j] + tr_upper(word[j]) + word[j + 1:]
    return word


def title_line(line, english):
    words = line.split(" ")
    out = []
    first = True
    en_lower = english.lstrip(LEAD + " ")[:1].islower()
    for w in words:
        if not w:
            out.append(w)
            continue
        if first:
            first = False
            if en_lower:
                out.append(w)
                continue
        out.append(cap_word(w))
    return " ".join(out)


def main():
    lines = (ROOT / "tr" / REL).read_bytes().decode("utf-8").split("\n")
    english = (ROOT / REL).read_bytes().decode("utf-8").split("\n")
    fixes = []
    npc = False
    for no, line in enumerate(lines, 1):
        if line.startswith("#("):
            name = line[2:line.index(")")]
            npc = name.isupper()
            continue
        if not npc or not line.strip():
            continue
        new = title_line(line.rstrip("\r"), english[no - 1])
        if new != line.rstrip("\r"):
            fixes.append((no, line.rstrip("\r"), new))
    text = "\n    # Style pass (2026-11-28): Ilwrath Title Case (araclar/ilwrath_baslik.py)\n"
    text += "".join(f"    (IL, {no}, {old!r}, {new!r}),\n" for no, old, new in fixes)
    if "--yaz" in sys.argv:
        path = ROOT / "anlam" / "duzeltmeler.py"
        src = path.read_text(encoding="utf-8")
        if "Ilwrath Title Case" in src:
            print("already in duzeltmeler.py")
            return
        end = src.rstrip().rindex("]")
        path.write_text(src[:end] + text.lstrip("\n") + "]\n", encoding="utf-8")
        print(f"{len(fixes)} fixes written")
    else:
        for no, old, new in fixes:
            print(f"{no}: {new}")
        print(len(fixes))


if __name__ == "__main__":
    main()
