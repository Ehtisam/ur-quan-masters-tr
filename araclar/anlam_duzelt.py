"""Apply meaning fixes from the line-by-line review (anlam/duzeltmeler.py).

Each fix is (tr_file, line_number, old, new): `old` is replaced by `new` on that
line of the translated file. The same full line is also replaced in the Gemini
answer files (gemini/cevap_*.txt) so that running birlestir.py again does not
bring the old text back. A first-time backup of every touched tr file goes to
anlam/yedek/.

Fixes are idempotent: a fix whose `new` text is already on the line is skipped.

Usage: python araclar/anlam_duzelt.py
"""

import importlib.util
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TR = ROOT / "tr"
GEMINI = ROOT / "gemini"
BACKUP = ROOT / "anlam" / "yedek"


def load_fixes():
    spec = importlib.util.spec_from_file_location("duzeltmeler", ROOT / "anlam" / "duzeltmeler.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.FIXES


def read_lines(path):
    return path.read_bytes().decode("utf-8").split("\n")


def write_lines(path, lines):
    path.write_bytes("\n".join(lines).encode("utf-8"))


def main():
    fixes = load_fixes()
    answers = {p: read_lines(p) for p in sorted(GEMINI.glob("cevap_*.txt"))}
    changed_answers = set()
    files = {}
    problems = 0

    for k, (rel, no, old, new) in enumerate(fixes):
        path = TR / rel
        if path not in files:
            files[path] = read_lines(path)
            backup = BACKUP / rel
            if not backup.exists():
                backup.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(path, backup)
        lines = files[path]
        line = lines[no - 1]
        # Already applied? When `new` contains `old`, finding `old` is not enough
        # (the fix would be applied again on every run); when `old` contains
        # `new` (a shortening), finding `new` is not enough either.
        if old in line and not (old in new and new in line):
            fixed = line.replace(old, new, 1)
        elif new in line:
            continue
        elif any(r == rel and n == no and nw in line for r, n, _, nw in fixes[k + 1:]):
            # A later fix rewrote the whole line (e.g. the Ilwrath Title Case
            # pass) and is already applied; this older fix is part of it.
            continue
        else:
            print(f"NOT FOUND {rel}:{no}: {old!r}\n    line: {line!r}")
            problems += 1
            continue
        lines[no - 1] = fixed
        hits = 0
        for apath, alines in answers.items():
            for i, aline in enumerate(alines):
                if aline.rstrip("\r") == line.rstrip("\r"):
                    alines[i] = fixed + ("\r" if aline.endswith("\r") else "")
                    changed_answers.add(apath)
                    hits += 1
        print(f"ok {rel}:{no} (gemini: {hits})")

    for path, lines in files.items():
        write_lines(path, lines)
    for apath in changed_answers:
        write_lines(apath, answers[apath])
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
