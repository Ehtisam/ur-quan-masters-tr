"""Turn translated virtual files (tr/sanal/*.txt) back into real game files.

- tr/sanal/lander.txt  -> tr/orijinal/base/lander/... (split at #(@@FILE ...))
- tr/sanal/<script>.txt -> the original script with its TFI / TEXT lines
  replaced, FONT paths pointed at the Turkish fonts, and CALL paths pointed at
  translated scripts. ending.txt (only CALLs) is rewritten as well.

Called by birlestir.py; can also be run on its own.
"""

from cevir import OUT_ROOT, ROOT, split_blocks
from ekparca import BASE, SCRIPTS, read, subtitle_spans

TR_SANAL = OUT_ROOT / "sanal"
TR_BASE = OUT_ROOT / "orijinal" / "base"


def write(path, lines):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes("\n".join(lines).encode("utf-8"))


def fix_paths(lines):
    out = []
    for line in lines:
        if line.startswith("FONT ") and "base/fonts/" in line:
            line = line.replace("base/fonts/", "addons/turkce/fonts/")
        if line.startswith("ANI base/"):           # title card redrawn in Turkish
            rel = line[len("ANI base/"):]
            if (TR_BASE / rel).exists():
                line = "ANI addons/turkce/" + rel
        if line.startswith("CALL base/"):
            rel = line[len("CALL base/"):]
            if (TR_BASE / rel).exists():
                line = "CALL addons/turkce/" + rel
        out.append(line)
    return out


def split_lander():
    src = TR_SANAL / "lander.txt"
    if not src.exists():
        return
    current, buf = None, []
    for line in read(src) + ["#(@@FILE END)"]:
        if line.startswith("#(@@FILE "):
            if current:
                write(OUT_ROOT / "orijinal" / current, buf)
            current = line[len("#(@@FILE "):-1]
            buf = []
            if current == "END":
                break
        else:
            buf.append(line)


def rebuild_scripts():
    for rel in SCRIPTS:
        name = rel.split("/")[-1]
        src = TR_SANAL / name
        if not src.exists():
            continue
        translated = {}
        for block in split_blocks(read(src)):
            if block[0].startswith("#(@@LINE "):
                idx = int(block[0][len("#(@@LINE "):-1])
                translated[idx] = "\n".join(block[1:]).rstrip("\n").split("\n")
        lines = read(BASE / rel)
        for idx, kind, texts in subtitle_spans(list(lines)):
            new = translated.get(idx)
            if not new or len(new) != len(texts):
                continue
            if kind == "TFI":
                lines[idx] = "TFI " + new[0]
                for k in range(1, len(new)):
                    lines[idx + k] = new[k]
            else:
                head = lines[idx].split(" ", 3)[:3]
                lines[idx] = " ".join(head + [new[0]])
        write(TR_BASE / rel, fix_paths(lines))
    # ending.txt only calls the other scripts
    if any((TR_BASE / r).exists() for r in SCRIPTS if r.startswith("cutscene/ending/")):
        write(TR_BASE / "cutscene/ending/ending.txt", fix_paths(read(BASE / "cutscene/ending/ending.txt")))


def main():
    split_lander()
    rebuild_scripts()


if __name__ == "__main__":
    main()
