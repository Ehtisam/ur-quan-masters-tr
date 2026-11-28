"""Check translated MegaMod blocks before they are merged.

Usage: python araclar/mm_kontrol.py megamod/is/ceviri_X.json [...]

For every key ("<file>|<block>") in the given translation files, compared with
megamod/is/isler.json:
- same number of lines; empty English lines stay empty
- Lua code blocks <% ... %> kept: same count and same calls; only the first
  (display) argument of comm.getColor / comm.swapIfSeeded /
  comm.removeIfSeeded may be translated
- no suffix glued right after a captain or ship name
- characters the game fonts can draw (ASCII + çÇşŞöÖüÜğĞİı), no â î û
- quotes: no closing backtick, no opening straight quote
- leading spaces like the English (warning)
Exit code 1 when an error is found.
"""

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ALLOWED = set(chr(c) for c in range(32, 127)) | set("çÇşŞöÖüÜğĞİı\t")
CODE = re.compile(r"<%.*?%>")
TRANSLATABLE = ("comm.getColor", "comm.swapIfSeeded", "comm.removeIfSeeded")
NAME_CALLS = ("getCaptainName", "getShipName")


def code_shape(block):
    """The code block with translatable string arguments blanked out."""
    if any(f in block for f in TRANSLATABLE):
        return re.sub(r'"[^"]*"', '""', block)
    return block


def check_line(en, tr, where, errors, warnings):
    if not en.strip():
        if tr.strip():
            errors.append(f"{where}: English line is empty, Turkish is not: {tr!r}")
        return
    if not tr.strip():
        errors.append(f"{where}: Turkish line is empty for {en!r}")
        return
    ce, ct = CODE.findall(en), CODE.findall(tr)
    if sorted(map(code_shape, ce)) != sorted(map(code_shape, ct)):
        errors.append(f"{where}: code blocks changed\n    EN {ce}\n    TR {ct}")
    for m in CODE.finditer(tr):
        if any(n in m.group(0) for n in NAME_CALLS):
            after = tr[m.end():m.end() + 1]
            if after and (after.isalpha() or after == "'"):
                errors.append(f"{where}: suffix glued to a name: {tr[m.start():m.end() + 6]!r}")
    bad = {c for c in CODE.sub("", tr) if c not in ALLOWED}
    if bad:
        errors.append(f"{where}: characters the fonts cannot draw: {''.join(sorted(bad))!r}")
    text = CODE.sub("", tr)
    if re.search(r"[A-Za-zÇŞÖÜĞİçşöüğı0-9.!?]`", text):
        errors.append(f"{where}: closing backtick (close with '): {tr!r}")
    if re.search(r"(^|\s)'[A-Za-zÇŞÖÜĞİçşöüğı]", text):
        warnings.append(f"{where}: opening straight quote (use `): {tr!r}")
    le, lt = len(en) - len(en.lstrip(" ")), len(tr) - len(tr.lstrip(" "))
    if le != lt:
        warnings.append(f"{where}: leading spaces {le} -> {lt}")
    if en.endswith(" ") != tr.endswith(" "):
        warnings.append(f"{where}: trailing space differs")


def main(paths):
    items = {i["key"]: i for i in json.loads((ROOT / "megamod/is/isler.json").read_text(encoding="utf-8"))}
    errors, warnings, seen = [], [], 0
    for p in paths:
        data = json.loads(Path(p).read_text(encoding="utf-8"))
        for key, lines in data.items():
            seen += 1
            item = items.get(key)
            if not item:
                errors.append(f"{key}: unknown key")
                continue
            if not isinstance(lines, list) or len(lines) != len(item["en"]):
                errors.append(f"{key}: {len(lines) if isinstance(lines, list) else '?'} lines, English has {len(item['en'])}")
                continue
            for n, (en, tr) in enumerate(zip(item["en"], lines)):
                check_line(en, tr, f"{key}:{n}", errors, warnings)
    for w in warnings:
        print("warning:", w)
    for e in errors:
        print("ERROR:", e)
    print(f"{seen} blocks checked, {len(errors)} errors, {len(warnings)} warnings")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
