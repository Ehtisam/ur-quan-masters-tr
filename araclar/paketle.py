"""Build the Turkish package for The Ur-Quan Masters.

Collects the translated files under tr/ and zips them into
content/packages/uqm-turkce.uqm. The game loads that package by itself; no
launch option is needed.

How the game picks it up (UQM 0.8.0, src/options.c and src/uqm/setup.c):
- Every .uqm/.zip in content/packages is mounted at the content root, and
  every .rmp in the root is loaded in sorted order. Our map is named
  zz-turkce.rmp so it loads after the game's uqm.rmp and wins.
- The 3DO voice add-on is loaded after that and points the conversations
  back at its English texts. Its folder addons/3dovoice is a virtual folder,
  so our package also places addons/3dovoice/zz-turkce.rmp there. When the
  game loads the voice add-on it loads every .rmp in that folder in sorted
  order, so our conversation entries come after 3dovoice.rmp. They keep the
  voice folder and timing file, so speech still plays with Turkish subtitles.

Usage: python paketle.py
"""

import re
import zipfile
from pathlib import Path
from yollar import UQM

ROOT = Path(__file__).resolve().parent.parent
GAME = UQM / "content"
BASE_TR = ROOT / "ceviri" / "orijinal"   # holds base/...
VOICE_TR = ROOT / "ceviri" / "orijinal"  # holds 3dovoice/...
OUT = GAME / "packages" / "uqm-turkce.uqm"
NAME = "turkce"                       # folder of our files inside the package
RMP = "zz-turkce.rmp"                 # sorts after uqm.rmp and 3dovoice.rmp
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
    voice = parse(voice_rmp())
    files = {}   # archive path -> local file
    lines = []          # zz-turkce.rmp at the root
    voice_lines = []    # addons/3dovoice/zz-turkce.rmp

    # 1. plain base files we translated: base/... -> turkce/...
    for local in sorted((BASE_TR / "base").rglob("*")):
        if local.is_file():
            rel = local.relative_to(BASE_TR).as_posix()           # base/...
            files[f"{NAME}/{rel[len('base/'):]}"] = local

    # 2. voice-version texts we translated: 3dovoice/... -> turkce/voice/...
    for local in sorted((VOICE_TR / "3dovoice").rglob("*.txt")):
        rel = local.relative_to(VOICE_TR).as_posix()              # 3dovoice/...
        files[f"{NAME}/voice/{rel[len('3dovoice/'):]}"] = local

    translated = set(files)

    for key, value in base.items():
        kind, _, path = value.partition(":")
        if kind == "FONTRES" and path.startswith("base/fonts/"):
            target = f"{NAME}/fonts/{path[len('base/fonts/'):]}"
            if any(p.startswith(target + "/") for p in translated):
                lines.append(f"{key} = FONTRES:{target}")
        elif kind in ("GFXRES", "STRTAB") and path.startswith("base/"):
            target = f"{NAME}/{path[len('base/'):]}"
            if target in translated:
                lines.append(f"{key} = {kind}:{target}")
        elif kind == "CONVERSATION":
            target = f"{NAME}/{path[len('base/'):]}"
            if target not in translated:           # only the voice version was translated
                target = f"{NAME}/voice/{path[len('base/comm/'):]}"
            if target in translated:               # speech off: like the game's own entry
                lines.append(f"{key} = CONVERSATION:{target}")
            v = voice.get(key)
            if v:                                  # speech on: voice texts, voice timing
                parts = v.split(":")               # CONVERSATION, text, voice dir, timing
                text = parts[1]
                if text.startswith("addons/3dovoice/"):
                    vt = f"{NAME}/voice/{text[len('addons/3dovoice/'):]}"
                else:
                    vt = f"{NAME}/{text[len('base/'):]}"
                if vt in translated:
                    voice_lines.append(f"{key} = CONVERSATION:{vt}:{parts[2]}:{parts[3]}")

    rmp = "\n".join(lines) + "\n"
    vrmp = "\n".join(voice_lines) + "\n"
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr(RMP, rmp)
        z.writestr(f"addons/3dovoice/{RMP}", vrmp)
        for arc, local in files.items():
            z.write(local, arc)
    print(f"{len(lines)} + {len(voice_lines)} (ses) kaynak, {len(files)} dosya -> {OUT}")


if __name__ == "__main__":
    main()
