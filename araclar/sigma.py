"""Check the Turkish interface strings against the boxes the game draws them in.

Box widths and fonts come from the UQM 0.8.0 source (sis.c, menu.c,
planets/devices.c, planets/cargo.c, planets/scan.c, confirm.c, units.h);
MegaMod keeps the same layout in its original (SD) mode. Widths are in SD
pixels. Each check prints the text, its width and the room it has.

Usage: python sigma.py [vanilla|megamod]
"""

import sys
from pathlib import Path

from genislik import BUILDS, Font, parse

ROOT = Path(__file__).resolve().parent.parent


def table(build):
    _, tr_root, _, tr_fonts = BUILDS[build]
    entries = parse(tr_root / "gamestrings.txt")
    sections = {}
    for tag, sec, lines in entries:
        sections.setdefault(sec, []).append("\n".join(lines))
    fonts = {n: Font(tr_fonts / f"{n}.fon") for n in ("tiny", "starcon", "micro")}
    return sections, fonts


def checks(S):
    """(where, font, room in px, text) for every string in a fixed-width box."""
    g = lambda sec, i: S[sec][i]
    out = []
    # PC menu (menu.c DrawPCMenu): StarCon font, RADAR_WIDTH + 2 - 4
    for s in S["MAINMENU_STRING_BASE"][:54]:     # MegaMod adds non-menu strings after these
        if "\n" in s or "%" in s or not s.strip():   # "Page %d of %d" is the settings pager
            continue
        out.append(("PC menüsü", "starcon", 54, s))
    # status message box (sis.c DrawStatusMessage): Tiny font, STATUS_MESSAGE_WIDTH
    st = lambda t: out.append(("durum mesajı", "tiny", 60, t))
    for i in range(3):
        for v in (3, 4):
            st(f"{g('OPTION_STRING_BASE', i)} {g('OPTION_STRING_BASE', v)}")
    st(g("NAMING_STRING_BASE", 0))
    st(f"{g('NAVIGATION_STRING_BASE', 4)} 99.9")
    st(f"{g('NAVIGATION_STRING_BASE', 5)}9.9")
    for s in S["CARGO_STRING_BASE"][2:]:
        st(s)
    st(f"9999 {g('STATUS_STRING_BASE', 0)}")
    st(f"9999 {g('STATUS_STRING_BASE', 1)}")
    st(f"{g('STATUS_STRING_BASE', 2)} {g('STATUS_STRING_BASE', 1)}")
    for m in S["MONTHS_STRING_BASE"][:12]:
        st(f"{m} 17·2155")
    # title box (sis.c DrawSISTitle): Tiny font, SIS_TITLE_WIDTH
    out.append(("başlık kutusu", "tiny", 55, g("STARBASE_STRING_BASE", 0)))
    for s in S["PLANET_NUMBER_BASE"]:
        out.append(("başlık kutusu", "tiny", 55, s))
    # message bar (sis.c DrawSISMessageEx): Tiny font, SIS_MESSAGE_WIDTH
    for s in S["STARBASE_STRING_BASE"][1:] + S["NAVIGATION_STRING_BASE"][:4]:
        out.append(("mesaj çubuğu", "tiny", 171, s))
    # device list (planets/devices.c): first word, then the rest, centred at x 40
    for s in S["DEVICE_STRING_BASE"][1:]:
        first, _, rest = s.partition(" ")
        out.append(("cihaz listesi 1. satır", "tiny", 40, first))
        if rest:
            out.append(("cihaz listesi 2. satır", "tiny", 40, rest))
    out.append(("cihaz başlığı", "starcon", 58, g("DEVICE_STRING_BASE", 0)))
    # cargo (planets/cargo.c)
    out.append(("kargo başlığı", "starcon", 58, g("CARGO_STRING_BASE", 0)))
    out.append(("kargo boş yer", "tiny", 40, g("CARGO_STRING_BASE", 1)))
    # flagship stats (sis.c DrawFlagshipStats): StarCon, left labels right-aligned at x 40
    for i in range(4):
        out.append(("amiral gemisi sol etiket", "starcon", 40, g("FLAGSHIP_STRING_BASE", i)))
    # weapon names start at x 45; the right labels on the same rows end at x 217
    for i in range(4, 8):
        for w in range(8, 13):
            out.append(("amiral gemisi silah + sağ etiket", "starcon", 217 - 45 - 3,
                        g("FLAGSHIP_STRING_BASE", w) + "\x01" + g("FLAGSHIP_STRING_BASE", i)))
    # orbital scan (planets/scan.c PC layout): left column x 5..163, right x 167..242.
    # MakeScanValue: two decimals below 10, one above, so "9.99" is the widest value.
    o = lambda i: g("ORBITSCAN_STRING_BASE", i)
    left = [o(0) + "9.99" + o(1), o(2) + o(3), o(2) + o(4), o(2) + "9.99" + o(5),
            o(6) + "-999° c", o(7) + o(8), o(7) + o(9) + " 9"]
    rightc = [o(10) + o(9) + " 9", o(11) + "9.99" + o(12), o(13) + "9.99" + o(12),
              o(14) + "9.99" + o(15), o(16) + "9.99" + o(17), o(18) + "99°"]
    for s in left:
        out.append(("yörünge taraması sol", "tiny", 158, s))
    for s in rightc:
        out.append(("yörünge taraması sağ", "tiny", 75, s))
    # quit box (confirm.c): StarCon, 80 wide, Yes/No centred in each half
    q = lambda i: g("QUITMENU_STRING_BASE", i)
    out.append(("çıkış kutusu", "starcon", 76, q(0)))
    out.append(("çıkış kutusu", "starcon", 38, q(1)))
    out.append(("çıkış kutusu", "starcon", 38, q(2)))
    # MegaMod only (MegaMod 0.8.5 source: menu.c Draw3DOMenuText, gameopt.c DrawLabel)
    if "TDO_MENU_STRING_BASE" in S:
        for s in S["TDO_MENU_STRING_BASE"]:
            s = s.split("|")[-1] if s.startswith("|") else s
            for line in s.split("\n"):
                if line.strip():
                    out.append(("3DO menü yazısı", "playmenu", 56, line))
    if "LABEL_STRING_BASE" in S:
        lab = S["LABEL_STRING_BASE"]
        for i, room in ((4, 69), (5, 69), (6, 72), (7, 72), (8, 72)):
            out.append(("kayıt ekranı etiketi", "label", room - 4, lab[i].split("|")[-1]))
    return out


def byte_checks(S):
    """MegaMod sis.c DrawSaveInfo copies these into small byte buffers."""
    if "TDO_MENU_STRING_BASE" not in S:
        return []
    m = S["MAINMENU_STRING_BASE"]
    return [("zorluk (TempDiff[11])", m[56], 10), ("zorluk (TempDiff[11])", m[57], 10),
            ("zorluk (TempDiff[11])", m[58], 10), ("genişletilmiş (TempExt[12])", m[59], 11),
            ("göçebe (TempNom[10], +/- ile)", m[60], 8)]


# vanilla setupmenu.c: columns per choice, in #(CHOICES) order
VANILLA_COLUMNS = [3, 2, 3, 3, 2, 2, 2, 2, 2, 2, 2, 2, 3, 2, 2, 3, 3, 2, 3, 3, 3, 2, 2, 2]


def setup_checks(build):
    """Settings menu (libs/graphics/widgets.c Widget_DrawChoice, Widget_DrawToolTips)."""
    _, tr_root, _, _ = BUILDS[build]
    entries = {tag: lines for tag, _, lines in parse(tr_root / "ui/setupmenu.txt")}
    font = "starcon" if build == "vanilla" else "player"
    out = []
    for tag, lines in entries.items():          # help lines: centred, not wrapped
        if tag.endswith("_DESC"):
            for l in lines:
                out.append(("ayar açıklaması", font, 316, l))
    labels = [l for l in entries.get("CHOICES", []) if l.strip()]
    for i, label in enumerate(labels):
        opts = [o for o in entries.get(f"CAT_{i}_OPTS", []) if o.strip()]
        if build == "vanilla":
            mc = VANILLA_COLUMNS[i] if i < len(VANILLA_COLUMNS) else 2
            home = 3 * (320 // ((mc + 1) * 2))
            step = 320 // (mc + 1)
            out.append(("ayar adı", font, home - 4, label + "\x00" + (opts[0] if opts else "")))
            for k, o in enumerate(opts):
                out.append(("ayar seçeneği", font, step - 4, o))
        else:                                    # name right-aligned at 153, option left at 167
            out.append(("ayar adı", font, 150, label))
            for o in opts:
                out.append(("ayar seçeneği", font, 139, o))
    return out


def main():
    build = sys.argv[1] if len(sys.argv) > 1 else "vanilla"
    S, fonts = table(build)
    _, _, _, tr_fonts = BUILDS[build]
    for extra in ("player", "playmenu", "label"):
        if (tr_fonts / f"{extra}.fon").exists():
            fonts[extra] = Font(tr_fonts / f"{extra}.fon")
    bad = 0
    for where, text, limit in byte_checks(S):
        if len(text.encode("utf-8")) > limit:
            bad += 1
            print(f"KESİLİYOR {where:27} {len(text.encode('utf-8')):4}/{limit:<4} {text!r}")
    for where, font, room, text in setup_checks(build):
        if "\x00" in text:                       # vanilla: name must end before the first option
            label, first = text.split("\x00")
            w = fonts[font].width(label)[0] + fonts[font].width(first)[0] // 2
            text = label
        else:
            w = fonts[font].width(text)[0]
        if w > room:
            bad += 1
            print(f"TAŞIYOR  {where:28} {w:4}/{room:<4} {text!r}")
    for where, font, room, text in checks(S):
        w = sum(fonts[font].width(part)[0] for part in text.split("\x01"))
        text = text.replace("\x01", " + ")
        if w > room:
            bad += 1
            print(f"TAŞIYOR  {where:28} {w:4}/{room:<4} {text!r}")
    print(f"{build}: {bad} taşma")


if __name__ == "__main__":
    main()
