"""Build the Turkish package for UQM MegaMod.

One file, content/addons/mm-turkce.uqm, holding two add-ons that MegaMod loads
by itself (src/uqm/setup.c):
  automods-sd/   loaded in the original (320x240) mode
  automods-hd/   loaded in HD mode (after mm-hd)
Both carry all translated texts; each carries the fonts and pictures of its mode.

Sources (megamod/tr, made by mm_hizala.py, mm_betik.py, mm_jenerik.py,
harfler_mm.py, and the picture tools):
  base/...          -> <addon>/...
  mm-3dovoice/...   -> <addon>/voice/...
  mm-hd/... (text)  -> automods-hd/hd/...
  base/fonts        -> automods-sd/fonts
  mm-hd/fonts       -> automods-hd/fonts
  megamod/grafik/sd/base/...  -> automods-sd/...   (redrawn SD pictures)
  megamod/grafik/hd/mm-hd/... -> automods-hd/hd/... (redrawn HD pictures)

Resource map entries are written for every resource of MegaMod's uqm.rmp,
mm-3dovoice/3dovoice.rmp and mm-hd/mm-hd.rmp whose file we translated. For
conversations that the voice add-on defines, its voice folder and timing file
are kept, so speech still plays with Turkish subtitles.

Usage: python araclar/paketle_mm.py
"""

import re
import zipfile
from pathlib import Path
from yollar import MEGAMOD

ROOT = Path(__file__).resolve().parent.parent
GAME = MEGAMOD / "content"
SRC = ROOT / "megamod" / "tr"
GFX = ROOT / "megamod" / "grafik"
MMO = ROOT / "megamod" / "orijinal"
OUT = GAME / "addons" / "mm-turkce.uqm"
SD, HD = "automods-sd", "automods-hd"


def parse(path):
    entries = []
    for line in path.read_text(encoding="utf-8").splitlines():
        m = re.match(r"\s*([^#=\s][^=]*?)\s*=\s*(\S+)\s*$", line)
        if m:
            entries.append((m.group(1), m.group(2)))
    return entries


def text_files(addon):
    """archive path -> bytes, for one add-on."""
    files = {}
    for p in sorted(SRC.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(SRC).as_posix()
        if "/fonts/" in rel:
            continue
        if rel.startswith("base/"):
            files[f"{addon}/{rel[5:]}"] = p
        elif rel.startswith("mm-3dovoice/"):
            files[f"{addon}/voice/{rel[len('mm-3dovoice/'):]}"] = p
        elif rel.startswith("mm-hd/") and addon == HD:
            files[f"{addon}/hd/{rel[len('mm-hd/'):]}"] = p
    font_root = SRC / ("base/fonts" if addon == SD else "mm-hd/fonts")
    for p in sorted(font_root.rglob("*")):
        if p.is_file():
            files[f"{addon}/fonts/{p.relative_to(font_root).as_posix()}"] = p
    gfx_root = GFX / ("sd/base" if addon == SD else "hd/mm-hd")
    if gfx_root.exists():
        for p in sorted(gfx_root.rglob("*")):
            if p.is_file():
                rel = p.relative_to(gfx_root).as_posix()
                files[f"{addon}/{rel}" if addon == SD else f"{addon}/hd/{rel}"] = p
    return files


def target_for(addon, path):
    """Game path of a MegaMod resource -> archive path of our file (or None)."""
    if path.startswith("base/fonts/"):
        return f"{addon}/fonts/{path[len('base/fonts/'):]}" if addon == SD else None
    if path.startswith("addons/mm-hd/fonts/"):
        return f"{addon}/fonts/{path[len('addons/mm-hd/fonts/'):]}" if addon == HD else None
    if path.startswith("base/"):
        return f"{addon}/{path[5:]}"
    if path.startswith("addons/mm-3dovoice/"):
        return f"{addon}/voice/{path[len('addons/mm-3dovoice/'):]}"
    if path.startswith("addons/mm-hd/") and addon == HD:
        return f"{addon}/hd/{path[len('addons/mm-hd/'):]}"
    return None


def script_bytes(addon, local):
    """Point FONT / ANI / CALL lines of a cutscene script at our files."""
    text = local.read_bytes().decode("utf-8")
    nl = "\r\n" if "\r\n" in text else "\n"
    out = []
    for line in text.split(nl):
        parts = line.split(" ")
        op = parts[0]
        if op in ("FONT", "FONT1X") and addon == SD and len(parts) >= 3 and parts[2].startswith("base/fonts/"):
            line = f"{op} {parts[1]} addons/{SD}/fonts/{parts[2][len('base/fonts/'):]}"
        elif op == "FONT4X" and addon == HD and len(parts) >= 3 and parts[2].startswith("addons/mm-hd/fonts/"):
            line = f"{op} {parts[1]} addons/{HD}/fonts/{parts[2][len('addons/mm-hd/fonts/'):]}"
        elif op == "CALL" and len(parts) >= 2 and parts[1].startswith("base/"):
            line = f"CALL addons/{addon}/{parts[1][5:]}"
        elif op in ("ANI", "ANI1X") and addon == SD and len(parts) >= 2:
            t = target_for(addon, parts[1])
            if t and (GFX / "sd" / parts[1]).exists():
                line = f"{op} addons/{t}"
        elif op == "ANI4X" and addon == HD and len(parts) >= 2:
            t = target_for(addon, parts[1])
            if t and (GFX / "hd" / parts[1][len("addons/"):]).exists():
                line = f"{op} addons/{t}"
        out.append(line)
    return nl.join(out).encode("utf-8")


def build(addon, z):
    files = text_files(addon)
    have = set(files)
    rmps = [MMO / "uqm.rmp", MMO / "mm-3dovoice" / "3dovoice.rmp"]
    if addon == HD:
        rmps.append(MMO / "mm-hd" / "mm-hd.rmp")
    entries = {}
    for rmp in rmps:                       # later maps win, like in the game
        for k, v in parse(rmp):
            entries[k] = v
    lines = []
    for key, value in sorted(entries.items()):
        kind, _, rest = value.partition(":")
        if kind == "CONVERSATION":
            parts = rest.split(":")
            t = target_for(addon, parts[0])
            if t in have:
                lines.append(f"{key} = CONVERSATION:addons/{t}" + "".join(":" + p for p in parts[1:]))
        elif kind == "FONTRES":
            t = target_for(addon, rest)
            if t and any(h.startswith(t + "/") for h in have):
                lines.append(f"{key} = FONTRES:addons/{t}")
        elif kind in ("STRTAB", "GFXRES"):
            t = target_for(addon, rest)
            if t in have:
                lines.append(f"{key} = {kind}:addons/{t}")
    rmp = "\n".join(lines) + "\n"
    z.writestr(f"{addon}/turkce.rmp", rmp)
    for arc, local in files.items():
        if "/cutscene/" in arc and arc.endswith(".txt") and not arc.endswith("credits.txt"):
            z.writestr(arc, script_bytes(addon, local))
        else:
            z.write(local, arc)
    (ROOT / "megamod" / f"turkce-{addon}.rmp").write_text(rmp, encoding="utf-8")
    return len(lines), len(files)


def main():
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
        for addon in (SD, HD):
            n, f = build(addon, z)
            print(f"{addon}: {n} resources, {f} files")
    print("->", OUT)


if __name__ == "__main__":
    main()
