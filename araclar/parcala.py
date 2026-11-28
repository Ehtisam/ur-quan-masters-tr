"""Split the remaining dialogue files into prompts for the Gemini web app.

Writes gemini/parca_NN.txt (guide + one section of text, ready to paste)
and an empty gemini/cevap_NN.txt next to each one, plus gemini/parcalar.json
that records which file and which blocks every part covers.

Usage: python parcala.py
"""

import json
from pathlib import Path

from cevir import GUIDE, OUT_ROOT, ROOT, split_blocks

MAX_CHARS = 15000
DIR = ROOT / "gemini"

# remaining files, in the order the player meets them (same as hepsi.sh)
ORDER = [
    ("ses", "3dovoice/melnorme/melnorme.txt"),
    ("orijinal", "base/comm/zoqfotpik/zoqfotpik.txt"),
    ("orijinal", "base/comm/probe/probe.txt"),
    ("orijinal", "base/comm/slylandro/slylandro.txt"),
    ("ses", "3dovoice/arilou/arilou.txt"),
    ("orijinal", "base/comm/pkunk/pkunk.txt"),
    ("orijinal", "base/comm/shofixti/shofixti.txt"),
    ("orijinal", "base/comm/supox/supox.txt"),
    ("ses", "3dovoice/utwig/utwig.txt"),
    ("ses", "3dovoice/syreen/syreen.txt"),
    ("orijinal", "base/comm/orz/orz.txt"),
    ("orijinal", "base/comm/umgah/umgah.txt"),
    ("orijinal", "base/comm/vux/vux.txt"),
    ("orijinal", "base/comm/thraddash/thraddash.txt"),
    ("orijinal", "base/comm/ilwrath/ilwrath.txt"),
    ("orijinal", "base/comm/druuge/druuge.txt"),
    ("orijinal", "base/comm/chmmr/chmmr.txt"),
    ("ses", "3dovoice/mycon/mycon.txt"),
    ("orijinal", "base/comm/yehat/yehat.txt"),
    ("orijinal", "base/comm/yehatrebels/yehatrebels.txt"),
    ("orijinal", "base/comm/kohrah/kohrah.txt"),
    ("orijinal", "base/comm/urquan/urquan.txt"),
    ("orijinal", "base/comm/talkingpet/talkingpet.txt"),
    ("orijinal", "base/comm/safeones/safeones.txt"),
]

PROMPT_TAIL = (
    "\n\n---\nTranslate the following section of a game text file into Turkish, "
    "following every rule above. Output only the translated section as plain text, "
    "without a code block.\n\n"
)


def main():
    DIR.mkdir(exist_ok=True)
    index = []
    n = 0
    for src_root, rel in ORDER:
        if (OUT_ROOT / src_root / rel).exists():
            continue
        raw = (ROOT / src_root / rel).read_bytes().decode("utf-8").replace("\r\n", "\n")
        blocks = split_blocks(raw.split("\n"))
        start = 0
        part_no = 0
        while start < len(blocks):
            size, end = 0, start
            while end < len(blocks):
                b = sum(len(l) + 1 for l in blocks[end])
                if end > start and size + b > MAX_CHARS:
                    break
                size += b
                end += 1
            n += 1
            part_no += 1
            text = "\n".join(l for b in blocks[start:end] for l in b).strip("\n")
            (DIR / f"parca_{n:02d}.txt").write_text(GUIDE + PROMPT_TAIL + text + "\n", encoding="utf-8")
            cevap = DIR / f"cevap_{n:02d}.txt"
            if not cevap.exists():
                cevap.write_text("", encoding="utf-8")
            index.append({"no": n, "root": src_root, "file": rel, "part": part_no,
                          "first_block": start, "last_block": end, "words": len(text.split())})
            start = end
    (DIR / "parcalar.json").write_text(json.dumps(index, indent=1, ensure_ascii=False), encoding="utf-8")
    for item in index:
        print(f"{item['no']:02d}  {item['file']}  bölüm {item['part']}  ({item['words']} kelime)")
    print(f"toplam {len(index)} parça")


if __name__ == "__main__":
    main()
