"""Translate the MegaMod cutscene scripts (intro, ending, game over, ship spins...).

Text in a script sits in:
  TFI <text>            subtitle, continued on the following non-command lines
  TEXT <x> <y> <text>   one-line text
  TEXTSPIN <x> <y> [<text>]  ship spin label, continued on following lines
  SPINSTAT <a> <b> <text>    ship stat label
Every span is looked up by its English text in:
  1. our translated vanilla scripts (intro, final), matched span by span
  2. megamod/betik_ceviri.json  {"English\\nlines": ["Turkish", "lines"]}
Spans found nowhere are written to megamod/is/betik_eksik.json and stay English.

The ship name on the spin line (e.g. TEXTSPIN 66 2 ANDROSYNTH GUARDIAN) is a race
and ship class name: kept, like in the dialogues.

Output: megamod/tr/<same path>. Font paths are rewritten when packing
(paketle_mm.py), not here.

Usage: python araclar/mm_betik.py
"""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MM = ROOT / "megamod" / "orijinal"
OUT = ROOT / "megamod" / "tr"
TABLE = ROOT / "megamod" / "betik_ceviri.json"
MISSING = ROOT / "megamod" / "is" / "betik_eksik.json"

COMMANDS = {"DRAW", "SPINSTAT", "TEXTSPIN", "WAIT", "SPINWAIT", "UNBATCH", "BATCH",
            "LINESPIN", "SYNC", "RESTBG", "DSYNC", "FONT4X", "FONT1X", "FONT", "TFI",
            "TFO", "DIMS", "ANI4X", "ANI1X", "ANI", "TBC", "TC", "STATBOX", "DITTY",
            "WAITDITTY", "GETRECT", "FTB", "FTC", "TFC", "CLS", "TVA", "MUSIC", "RESYNC",
            "TE", "CALL", "SAVEBG", "FTW", "TEXT", "LINE", "FE", "SPIN", "PLAY"}

SCRIPTS = sorted([p.relative_to(MM).as_posix() for p in (MM / "base" / "cutscene").rglob("*.txt")]
                 + [p.relative_to(MM).as_posix() for p in (MM / "mm-hd" / "cutscene").rglob("*.txt")])
VANILLA = {  # MegaMod script -> (our English vanilla script, our Turkish one)
    "base/cutscene/intro/intro.txt": "cutscene/intro/intro.txt",
    "base/cutscene/ending/final.txt": "cutscene/ending/final.txt",
}


def read(path):
    return path.read_bytes().decode("utf-8").replace("\r", "").split("\n")


def is_command(line):
    tok = line.split(" ")[0]
    return tok in COMMANDS


def spans(lines):
    """(start index, kind, number of head fields kept, text lines)."""
    i = 0
    while i < len(lines):
        line = lines[i]
        parts = line.split(" ")
        kind = parts[0]
        if kind in ("TFI", "TEXTSPIN"):
            keep = 1 if kind == "TFI" else 3
            head = " ".join(parts[:keep])
            first = line[len(head) + 1:] if len(line) > len(head) else ""
            texts = [first]
            j = i + 1
            # text runs until the next command or tag; empty lines inside a
            # subtitle are part of it, trailing empty lines are not
            while j < len(lines) and not lines[j].startswith("#(") and not is_command(lines[j]):
                texts.append(lines[j])
                j += 1
            while len(texts) > 1 and not texts[-1].strip():
                texts.pop()
                j -= 1
            j = max(j, i + 1)
            if kind == "TEXTSPIN" and not first:
                texts = texts[1:]
                yield i + 1, kind, None, texts
            else:
                yield i, kind, keep, texts
            i = j
            continue
        if kind in ("TEXT", "SPINSTAT") and len(parts) >= 4:
            yield i, kind, 3, [" ".join(parts[3:])]
        i += 1


def put(lines, start, keep, new):
    """Write translated text lines back into the script."""
    if keep is None:                    # text starts on the line after the command
        for k, t in enumerate(new):
            lines[start + k] = t
        return
    head = " ".join(lines[start].split(" ")[:keep])
    lines[start] = head + " " + new[0]
    for k in range(1, len(new)):
        lines[start + k] = new[k]


def main():
    table = json.loads(TABLE.read_text(encoding="utf-8")) if TABLE.exists() else {}
    # 1. pairs from our vanilla scripts
    for mm_rel, van_rel in VANILLA.items():
        en = read(ROOT / "orijinal" / "base" / van_rel)
        tr = read(ROOT / "tr" / "orijinal" / "base" / van_rel)
        for (_, _, _, te), (_, _, _, tt) in zip(spans(en), spans(tr)):
            table.setdefault("\n".join(te), tt)
    missing = {}
    done = kept = 0
    for rel in SCRIPTS:
        lines = read(MM / rel)
        found = list(spans(lines))      # scripts without text are written too (their ANI paths)
        for start, kind, keep, texts in found:
            key = "\n".join(texts)
            if kind == "TEXTSPIN" and not any(c.islower() for c in key):
                kept += 1            # ship title (race + class name) or a code like (2418-B)
                continue
            new = table.get(key)
            if new is None or len(new) != len(texts):
                missing.setdefault(key, {"lines": texts, "where": []})["where"].append(f"{rel}:{start + 1}:{kind}")
                continue
            put(lines, start, keep, new)
            done += 1
        dst = OUT / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes("\n".join(lines).encode("utf-8"))
    MISSING.parent.mkdir(parents=True, exist_ok=True)
    MISSING.write_text(json.dumps(missing, ensure_ascii=False, indent=1), encoding="utf-8")
    words = sum(len(k.split()) for k in missing)
    print(f"{done} spans translated, {len(missing)} unique spans missing ({words} words) -> {MISSING}")


if __name__ == "__main__":
    main()
