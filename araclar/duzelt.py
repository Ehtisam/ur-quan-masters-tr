"""Re-translate only the broken blocks of the Gemini answers.

    python duzelt.py hazirla   -> gemini/duzelt_parca.txt (broken blocks, lines numbered)
    python duzelt.py uygula    -> reads gemini/duzelt_cevap.txt and puts the fixed
                                  blocks into the matching cevap_NN.txt files

Every line is shown as "[n] text"; the answer must keep the same tags and the
same [n] numbers, one line per number.
"""

import json
import re
import sys

from birlestir import DIR, answer_lines, repair
from cevir import GUIDE, ROOT, split_blocks


def core(block):
    return "\n".join(block[1:]).rstrip("\n").split("\n")


def broken():
    """Yield (part_no, original_block) for every block whose line count is wrong."""
    index = json.loads((DIR / "parcalar.json").read_text(encoding="utf-8"))
    for it in index:
        raw = (ROOT / it["root"] / it["file"]).read_bytes().decode("utf-8").replace("\r\n", "\n")
        orig = split_blocks(raw.split("\n"))[it["first_block"]:it["last_block"]]
        lines = answer_lines(DIR / f"cevap_{it['no']:02d}.txt", orig[0][0].startswith("#("))
        if lines is None:
            continue
        lines = repair(orig, lines)
        new = {b[0].rstrip(): b for b in split_blocks(lines)}
        for o in orig:
            n = new.get(o[0].rstrip())
            if n is None or len(core(n)) != len(core(o)):
                yield it["no"], o


def hazirla():
    out = []
    count = 0
    for no, block in broken():
        out.append(f"#(@@PART {no}) {block[0]}")
        for k, line in enumerate(core(block), 1):
            out.append(f"[{k}] {line}")
        out.append("")
        count += 1
    note = (
        "\n\n---\nBelow are single blocks from different files. Each block starts with a line like "
        "`#(@@PART 5) #(TAG)`: copy that line exactly. Every following line starts with a number in "
        "brackets like [1], [2]. Translate the text after the number into Turkish and keep the number. "
        "Output exactly one line for every number, in the same order: never merge two numbered lines "
        "and never split one. An empty numbered line stays empty (just the number). "
        "Output only the blocks, as plain text without a code block.\n\n"
    )
    (DIR / "duzelt_parca.txt").write_text(GUIDE + note + "\n".join(out) + "\n", encoding="utf-8")
    if not (DIR / "duzelt_cevap.txt").exists():
        (DIR / "duzelt_cevap.txt").write_text("", encoding="utf-8")
    print(f"{count} blok -> gemini/duzelt_parca.txt")


def uygula():
    text = (DIR / "duzelt_cevap.txt").read_text(encoding="utf-8-sig").replace("\r\n", "\n")
    fixes, current, nums = {}, None, {}

    def close():
        if current and nums:
            top = max(nums)
            if all(k in nums for k in range(1, top + 1)):
                fixes.setdefault(current[0], {})[current[1].rstrip()] = [nums[k] for k in range(1, top + 1)]

    for line in text.split("\n") + ["#(@@PART END) x"]:
        m = re.match(r"\s*#\(@@PART (\w+)\)\s*(#\(.*)$", line)
        if m:
            close()
            if m.group(1) == "END":
                break
            current, nums = (int(m.group(1)), m.group(2)), {}
            continue
        if not current:
            continue
        # a line may hold several numbered pieces when Gemini merged them: split at each [n]
        for piece in re.split(r"(?=\[\d+\])", line):
            n = re.match(r"\s*\[(\d+)\]\s?(.*)$", piece)
            if n:
                nums[int(n.group(1))] = n.group(2).rstrip()
    applied, problems = 0, []
    wanted = {}
    for no, block in broken():
        wanted.setdefault(no, {})[block[0].rstrip()] = block
    for no, blocks in wanted.items():
        path = DIR / f"cevap_{no:02d}.txt"
        index = json.loads((DIR / "parcalar.json").read_text(encoding="utf-8"))
        it = next(i for i in index if i["no"] == no)
        raw = (ROOT / it["root"] / it["file"]).read_bytes().decode("utf-8").replace("\r\n", "\n")
        orig = split_blocks(raw.split("\n"))[it["first_block"]:it["last_block"]]
        cur = repair(orig, answer_lines(path, orig[0][0].startswith("#(")))
        cur_blocks = {b[0].rstrip(): b for b in split_blocks(cur)}
        for tag, ob in blocks.items():
            new = fixes.get(no, {}).get(tag)
            if new is None or len(new) != len(core(ob)):
                problems.append(f"{no:02d} {tag.split(')')[0]})")
                continue
            trailing = len(ob) - 1 - len(core(ob))
            cur_blocks[tag] = [ob[0]] + new + [""] * trailing
            applied += 1
        rebuilt = []
        for ob in orig:
            rebuilt.extend(cur_blocks.get(ob[0].rstrip(), ob))
        path.write_text("\n".join(rebuilt), encoding="utf-8")
    print(f"{applied} blok düzeltildi")
    if problems:
        print("hâlâ sorunlu:", ", ".join(problems))


if __name__ == "__main__":
    {"hazirla": hazirla, "uygula": uygula}[sys.argv[1]]()
