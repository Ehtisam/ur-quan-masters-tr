"""Build the Turkish add-on package for The Ur-Quan Masters.

Collects the translated files under tr/, writes a resource map (turkce.rmp)
that points the game's resources at them, and zips everything into
content/addons/uqm-turkce.uqm. Enable it with:  uqm.exe --addon turkce

For conversations that the 3DO voice add-on also defines, the voice folder
and timing file of 3dovoice are kept, so speech still plays with Turkish
subtitles.

Usage: python paketle.py
"""

import re
import zipfile
from pathlib import Path
from yollar import UQM

ROOT = Path(__file__).resolve().parent.parent
GAME = UQM / "content"
TR = ROOT / "tr"
OUT = GAME / "addons" / "uqm-turkce.uqm"
NAME = "turkce"
VOICE_PKG = GAME / "addons" / "uqm-0.8.0-voice.uqm"


def base_rmp():
    with zipfile.ZipFile(GAME / "packages" / "uqm-0.8.0-content.uqm") as z:
        return z.read("uqm.rmp").decode("utf-8")


def voice_rmp():
    with zipfile.ZipFile(VOICE_PKG) as z:
        return z.read("3dovoice/3dovoice.rmp").decode("utf-8")


def parse(rmp):
    entries = {}
    for line in rmp.splitlines():
        m = re.match(r"\s*([^#=\s][^=]*?)\s*=\s*(\S+)\s*$", line)
        if m:
            entries[m.group(1)] = m.group(2)
    return entries


def main():
    base = parse(base_rmp())
    voice = parse(voice_rmp()) if VOICE_PKG.exists() else {}
    files = {}   # archive path -> local file
    lines = []

    # 1. plain base files we translated: base/... -> addons/turkce/...
    for local in sorted((TR / "orijinal").rglob("*")):
        if local.is_file():
            rel = local.relative_to(TR / "orijinal").as_posix()   # base/...
            files[f"{NAME}/{rel[len('base/'):]}"] = local

    # 2. voice-version texts we translated: 3dovoice/... -> addons/turkce/voice/...
    voice_root = TR / "ses"
    if voice_root.exists():
        for local in sorted(voice_root.rglob("*.txt")):
            rel = local.relative_to(voice_root).as_posix()        # 3dovoice/...
            files[f"{NAME}/voice/{rel[len('3dovoice/'):]}"] = local

    translated = set(files)

    for key, value in base.items():
        kind, _, path = value.partition(":")
        if kind == "FONTRES" and path.startswith("base/fonts/"):
            target = f"{NAME}/fonts/{path[len('base/fonts/'):]}"
            if any(p.startswith(target + "/") for p in translated):
                lines.append(f"{key} = FONTRES:addons/{target}")
        elif kind == "GFXRES" and path.startswith("base/"):    # redrawn interface images
            target = f"{NAME}/{path[len('base/'):]}"
            if target in translated:
                lines.append(f"{key} = GFXRES:addons/{target}")
        elif kind == "STRTAB" and path.startswith("base/"):
            target = f"{NAME}/{path[len('base/'):]}"
            if target in translated:
                lines.append(f"{key} = STRTAB:addons/{target}")
        elif kind == "CONVERSATION":
            v = voice.get(key)
            if v:
                parts = v.split(":")      # CONVERSATION, text, voice dir, timing
                text = parts[1]
                if text.startswith("addons/3dovoice/"):
                    target = f"{NAME}/voice/{text[len('addons/3dovoice/'):]}"
                else:
                    target = f"{NAME}/{text[len('base/'):]}"
                if target in translated:
                    lines.append(f"{key} = CONVERSATION:addons/{target}:{parts[2]}:{parts[3]}")
            else:
                target = f"{NAME}/{path[len('base/'):]}"
                if target in translated:
                    lines.append(f"{key} = CONVERSATION:addons/{target}")

    rmp = "\n".join(lines) + "\n"
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr(f"{NAME}/{NAME}.rmp", rmp)
        for arc, local in files.items():
            z.write(local, arc)
    (ROOT / f"{NAME}.rmp").write_text(rmp, encoding="utf-8")
    print(f"{len(lines)} kaynak, {len(files)} dosya -> {OUT}")
    print(rmp)


if __name__ == "__main__":
    main()
