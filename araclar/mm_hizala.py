"""Carry the Turkish translation over to the MegaMod texts.

MegaMod (megamod/orijinal, extracted from its packages) changed many English
files: typo fixes, fragment lines merged into one line with Lua code
(<% ... %>), new tags, new menus. This script splits every file into tag
blocks (a "#(" line and the lines under it) and aligns the MegaMod blocks with
the blocks of the English file we translated:

- identical block            -> the Turkish block is copied
- only spacing differs        -> the Turkish block is copied, leading spaces
                                 shifted like the English
- anything else               -> a work item (MegaMod English + the closest old
                                 English/Turkish pair as reference)

Output:
  megamod/tr/<same path>       draft Turkish files (work items still English)
  megamod/is/isler.json        work items
  megamod/is/rapor.txt         counts per file

Translated work items go into megamod/is/ceviri_*.json as
{"<file>|<block index>": ["line", ...]}; `python mm_hizala.py` reads them and
puts them into the drafts (a block whose line count does not match is refused).

Usage: python araclar/mm_hizala.py
"""

import difflib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MM = ROOT / "megamod" / "orijinal"
OUT = ROOT / "megamod" / "tr"
IS = ROOT / "megamod" / "is"

VOICE_RACES = {"arilou", "melnorme", "mycon", "starbase", "syreen", "utwig"}


def read(path):
    return path.read_bytes().decode("utf-8").replace("\r", "").split("\n")


def blocks(lines):
    out, cur = [], [None, []]
    for line in lines:
        if line.startswith("#("):
            if cur[0] is not None or cur[1]:
                out.append(cur)
            cur = [line, []]
        else:
            cur[1].append(line)
    out.append(cur)
    return out


def key(b):
    return (b[0] or "") + "\n" + "\n".join(b[1])


def norm(b):
    return (b[0] or "").strip() + "\n" + "\n".join(l.strip() for l in b[1]).strip()


def lead(s):
    return len(s) - len(s.lstrip(" "))


def pairs():
    """MegaMod file -> (old English, old Turkish)."""
    out = {}
    for mm in sorted(MM.rglob("*.txt")):
        rel = mm.relative_to(MM).as_posix()
        parts = rel.split("/")
        en = tr = None
        if parts[0] == "base" and parts[1] == "comm":
            race = parts[2]
            if race in VOICE_RACES:
                en = ROOT / "ses" / "3dovoice" / race / f"{race}.txt"
                tr = ROOT / "tr" / "ses" / "3dovoice" / race / f"{race}.txt"
            else:
                en = ROOT / "orijinal" / rel
                tr = ROOT / "tr" / "orijinal" / rel
        elif parts[0] == "mm-3dovoice":
            en = ROOT / "ses" / "3dovoice" / "/".join(parts[1:])
            tr = ROOT / "tr" / "ses" / "3dovoice" / "/".join(parts[1:])
        elif rel in ("base/gamestrings.txt", "base/ui/setupmenu.txt") or parts[1] == "lander":
            en = ROOT / "orijinal" / rel
            tr = ROOT / "tr" / "orijinal" / rel
        elif rel == "mm-hd/lander/bio/vuxbeast.txt":
            en = ROOT / "orijinal" / "base/lander/bio/vuxbeast.txt"
            tr = ROOT / "tr" / "orijinal" / "base/lander/bio/vuxbeast.txt"
        else:
            continue   # scripts, credits, ship names: handled elsewhere
        out[rel] = (en if en and en.exists() else None, tr if tr and tr.exists() else None)
    return out


def align(rel, en_path, tr_path, translations):
    mm_b = blocks(read(MM / rel))
    items = []
    result = [None] * len(mm_b)
    if en_path and tr_path:
        en_b, tr_b = blocks(read(en_path)), blocks(read(tr_path))
        assert len(en_b) == len(tr_b), rel
        sm = difflib.SequenceMatcher(None, [norm(b) for b in en_b], [norm(b) for b in mm_b], autojunk=False)
        for op, i1, i2, j1, j2 in sm.get_opcodes():
            if op != "equal":
                continue
            for i, j in zip(range(i1, i2), range(j1, j2)):
                e, t, m = en_b[i], list(tr_b[i]), mm_b[j]
                e = [e[0], list(e[1])]
                t = [t[0], list(t[1])]
                # trailing empty lines may differ (missing newline at end of file)
                while len(t[1]) > len(m[1]) and not t[1][-1].strip() and not e[1][-1].strip():
                    t[1].pop(); e[1].pop()
                while len(t[1]) < len(m[1]) and not m[1][len(t[1])].strip():
                    t[1].append(m[1][len(t[1])]); e[1].append(m[1][len(e[1])])
                if len(t[1]) != len(m[1]):
                    continue
                lines = []
                for le, lt, lm in zip(e[1], t[1], m[1]):
                    if le == lm or not lt.strip():
                        lines.append(lt if le == lm else lm if not lt.strip() else lt)
                    else:
                        lines.append(" " * max(0, lead(lt) + lead(lm) - lead(le)) + lt.lstrip(" "))
                result[j] = lines
        by_tag = {}
        for e, t in zip(en_b, tr_b):
            if e[0]:
                by_tag.setdefault(e[0].split(")")[0], []).append((e, t))
    else:
        by_tag = {}
    for j, m in enumerate(mm_b):
        if result[j] is not None:
            continue
        k = f"{rel}|{j}"
        if k in translations:
            new = translations[k]
            if len(new) == len(m[1]):
                result[j] = new
                continue
            print(f"line count mismatch, refused: {k} ({len(new)} != {len(m[1])})")
        if not any(l.strip() for l in m[1]):
            result[j] = list(m[1])
            continue
        ref = []
        if m[0]:
            name = m[0].split(")")[0]
            stem = name.rstrip("0123456789")
            for tag, lst in by_tag.items():
                if tag == name or (tag.rstrip("0123456789") == stem and stem != "#("):
                    ref.extend({"en": e[1], "tr": t[1], "tag": e[0]} for e, t in lst[:3])
        # lines that are unchanged from a same-tag reference block
        same = 0
        if ref:
            r0 = ref[0]
            old = {l.strip(): tl for l, tl in zip(r0["en"], r0["tr"]) if l.strip()}
            same = sum(1 for l in m[1] if l.strip() and l.strip() in old)
        changed_words = sum(len(l.split()) for l in m[1]
                            if not (ref and l.strip() in {x.strip() for x in ref[0]["en"]}))
        items.append({"key": k, "file": rel, "tag": m[0], "en": m[1], "ref": ref[:6],
                      "changed_words": changed_words, "unchanged_lines": same})
        result[j] = list(m[1])     # English until translated
    out_lines = []
    for m, lines in zip(mm_b, result):
        if m[0] is not None:
            out_lines.append(m[0])
        out_lines.extend(lines)
    dst = OUT / rel
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_bytes("\n".join(out_lines).encode("utf-8"))
    return items, len(mm_b)


def main():
    IS.mkdir(parents=True, exist_ok=True)
    translations = {}
    for f in sorted(IS.glob("ceviri_*.json")):
        translations.update(json.loads(f.read_text(encoding="utf-8")))
    all_items, report = [], []
    for rel, (en, tr) in pairs().items():
        items, n = align(rel, en, tr, translations)
        all_items.extend(items)
        words = sum(len(" ".join(i["en"]).split()) for i in items)
        changed = sum(i["changed_words"] for i in items)
        report.append(f"{rel}: {n} blocks, {len(items)} to translate ({words} words, {changed} changed)")
    (IS / "isler.json").write_text(json.dumps(all_items, ensure_ascii=False, indent=1), encoding="utf-8")
    total = sum(len(" ".join(i["en"]).split()) for i in all_items)
    changed = sum(i["changed_words"] for i in all_items)
    report.append(f"TOTAL: {len(all_items)} blocks, {total} words, {changed} changed words")
    (IS / "rapor.txt").write_text("\n".join(report) + "\n", encoding="utf-8")
    print("\n".join(report))
    apply_fixes()


def apply_fixes():
    """megamod/duzeltmeler.py: (old, new) replacements over all Turkish MegaMod files."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("mmfix", ROOT / "megamod" / "duzeltmeler.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    hits = {old: 0 for old, _ in mod.FIXES}
    for path in OUT.rglob("*.txt"):
        text = path.read_bytes().decode("utf-8")
        new = text
        for old, rep in mod.FIXES:
            if old in new:
                hits[old] += new.count(old)
                new = new.replace(old, rep)
        if new != text:
            path.write_bytes(new.encode("utf-8"))
    missing = [o for o, n in hits.items() if n == 0]
    print(f"fixes: {sum(hits.values())} replacements" + (f", NOT FOUND: {missing}" if missing else ""))


if __name__ == "__main__":
    main()
