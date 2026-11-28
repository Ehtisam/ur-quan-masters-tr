"""Check the Gemini answers in gemini/cevap_NN.txt and build the translated files.

For every part: empty answer -> waiting, broken format -> reported with the
reason, good -> accepted. When every part of a file is good, the file is
written under tr/ and the add-on is rebuilt with paketle.py.

Usage: python birlestir.py
"""

import json
import subprocess
import sys
from pathlib import Path

from cevir import OUT_ROOT, ROOT, check, clean, restore_spacing, split_blocks

DIR = ROOT / "gemini"


def answer_lines(path, starts_with_tag):
    text = path.read_text(encoding="utf-8-sig")
    if not text.strip():
        return None
    lines = clean(text)
    if starts_with_tag:
        # drop chatter such as "İşte çeviri:" before the first tag
        for i, l in enumerate(lines):
            if l.startswith("#("):
                lines = lines[i:]
                break
    return lines


def repair(orig_blocks, lines):
    """Fix harmless differences block by block.

    - tag lines that only differ in trailing spaces get the original tag back
    - if Gemini dropped or added empty lines or leading spaces but kept the same
      number of non-empty lines, the original layout is restored
    """
    new_blocks = {b[0].rstrip(): b for b in split_blocks(lines)}
    out = []
    for o in orig_blocks:
        n = new_blocks.get(o[0].rstrip())
        if n is None:
            return lines  # a block is missing; leave it to check() to report
        o_body = "\n".join(o[1:]).rstrip("\n").split("\n")
        n_body = "\n".join(n[1:]).rstrip("\n").split("\n")
        o_full = [l for l in o_body if l.strip()]
        n_full = [l for l in n_body if l.strip()]
        if len(o_body) != len(n_body) and len(o_full) == len(n_full):
            it = iter(n_full)
            fixed = []
            for l in o_body:
                if l.strip():
                    indent = l[: len(l) - len(l.lstrip())]
                    fixed.append(indent + next(it).lstrip())
                else:
                    fixed.append(l)
            n_body = fixed
        out.append(o[0])
        out.extend(n_body)
        out.extend([""] * (len(o) - 1 - len(o_body)))
    return out


def main():
    index = json.loads((DIR / "parcalar.json").read_text(encoding="utf-8"))
    by_file = {}
    for item in index:
        by_file.setdefault((item["root"], item["file"]), []).append(item)

    written = 0
    report = []
    for (root, rel), parts in by_file.items():
        if (OUT_ROOT / root / rel).exists():
            continue
        raw = (ROOT / root / rel).read_bytes().decode("utf-8")
        newline = "\r\n" if "\r\n" in raw else "\n"
        blocks = split_blocks(raw.replace("\r\n", "\n").split("\n"))
        out, ok = [], True
        for p in parts:
            orig = blocks[p["first_block"]:p["last_block"]]
            lines = answer_lines(DIR / f"cevap_{p['no']:02d}.txt", orig[0][0].startswith("#("))
            if lines is None:
                report.append(f"{p['no']:02d}: bekliyor")
                ok = False
                continue
            lines = repair(orig, lines)
            problem = check(orig, lines)
            if problem:
                report.append(f"{p['no']:02d}: BOZUK ({problem}) - bu parçayı Gemini'ye yeniden yapıştır")
                ok = False
                continue
            report.append(f"{p['no']:02d}: tamam")
            out.extend(restore_spacing(orig, lines))
        if ok:
            dst = OUT_ROOT / root / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_bytes(newline.join(out).encode("utf-8"))
            report.append(f"   -> {rel} tamamlandı ve yazıldı")
            written += 1

    print("\n".join(report))
    if written:
        import dagit
        dagit.main()
        subprocess.run([sys.executable, str(Path(__file__).with_name("paketle.py"))], check=True,
                       stdout=subprocess.DEVNULL)
        print(f"{written} dosya yamaya eklendi, eklenti yeniden paketlendi.")


if __name__ == "__main__":
    main()
