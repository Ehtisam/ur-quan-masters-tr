"""Add the non-dialogue texts to the Gemini parts (numbers after the dialogues).

- ui/setupmenu.txt: added as a normal file.
- lander/*.txt (surface reports): joined into one virtual file sanal/lander.txt,
  every file starts with a marker tag  #(@@FILE base/lander/...).
- intro and ending scripts: only the subtitle lines (TFI / TEXT) are pulled out
  into sanal/<name>.txt as  #(@@LINE n)  blocks; dagit.py puts them back.

Usage: python ekparca.py   (run after parcala.py)
"""

import json

from cevir import GUIDE, OUT_ROOT, ROOT, split_blocks
from parcala import DIR, MAX_CHARS, PROMPT_TAIL

SANAL = ROOT / "sanal"
BASE = ROOT / "orijinal" / "base"
SCRIPTS = ["cutscene/intro/intro.txt", "cutscene/ending/victory1.txt",
           "cutscene/ending/victory2.txt", "cutscene/ending/final.txt"]
COMMANDS = {"DRAW", "BATCH", "WAIT", "SYNC", "DSYNC", "TFI", "TFO", "FTB", "FTC", "FONT",
            "TFC", "TEXT", "DIMS", "TC", "CLS", "ANI", "LINE", "TE", "MUSIC", "TVA",
            "TBC", "CALL", "FE", "FTW"}


def read(path):
    return path.read_bytes().decode("utf-8").replace("\r\n", "\n").split("\n")


def subtitle_spans(lines):
    """Yield (index, kind, text_lines) for every subtitle in a script."""
    i = 0
    while i < len(lines):
        line = lines[i]
        if line.startswith("TFI "):
            texts = [line[4:]]
            j = i + 1
            while j < len(lines) and lines[j] and not lines[j].startswith("#(") \
                    and lines[j].split(" ")[0] not in COMMANDS:
                texts.append(lines[j])
                j += 1
            yield i, "TFI", texts
            i = j
            continue
        if line.startswith("TEXT "):
            parts = line.split(" ", 3)
            if len(parts) == 4:
                yield i, "TEXT", [parts[3]]
        i += 1


def build_virtual():
    SANAL.mkdir(exist_ok=True)
    made = []
    # lander reports
    out = []
    for f in sorted((BASE / "lander").rglob("*.txt")):
        out.append(f"#(@@FILE {f.relative_to(ROOT / 'orijinal').as_posix()})")
        out.extend(read(f))
    (SANAL / "lander.txt").write_text("\n".join(out), encoding="utf-8")
    made.append("lander.txt")
    # scripts
    for rel in SCRIPTS:
        lines = read(BASE / rel)
        out = []
        for idx, kind, texts in subtitle_spans(lines):
            out.append(f"#(@@LINE {idx})")
            out.extend(texts)
            out.append("")
        if not out:
            continue  # animation only, no subtitles
        name = rel.split("/")[-1]
        (SANAL / name).write_text("\n".join(out), encoding="utf-8")
        made.append(name)
    return made


def main():
    index_path = DIR / "parcalar.json"
    index = json.loads(index_path.read_text(encoding="utf-8"))
    index = [i for i in index if i["root"] not in ("sanal",) and i["file"] != "base/ui/setupmenu.txt"]
    n = max((i["no"] for i in index), default=0)
    jobs = [("orijinal", "base/ui/setupmenu.txt")] + [("sanal", v) for v in build_virtual()]
    for src_root, rel in jobs:
        if (OUT_ROOT / src_root / rel).exists():
            continue
        blocks = split_blocks(read(ROOT / src_root / rel))
        start, part_no = 0, 0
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
            note = ""
            if src_root == "sanal":
                note = ("Lines like #(@@FILE ...) and #(@@LINE ...) are markers: copy them exactly. "
                        "Text written in CAPITALS must stay in Turkish capitals (use İ and I correctly).\n\n")
            (DIR / f"parca_{n:02d}.txt").write_text(GUIDE + PROMPT_TAIL + note + text + "\n", encoding="utf-8")
            cevap = DIR / f"cevap_{n:02d}.txt"
            if not cevap.exists():
                cevap.write_text("", encoding="utf-8")
            index.append({"no": n, "root": src_root, "file": rel, "part": part_no,
                          "first_block": start, "last_block": end, "words": len(text.split())})
            print(f"{n:02d}  {src_root}/{rel}  bölüm {part_no}  ({len(text.split())} kelime)")
            start = end
    index_path.write_text(json.dumps(index, indent=1, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
