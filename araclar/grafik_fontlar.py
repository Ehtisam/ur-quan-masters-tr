"""Pixel fonts for redrawing interface labels.

Letters that exist in the original labels are cut out of those images, so the
redrawn text looks exactly like the old one; missing letters (J K Y Z W and the
Turkish ones) are drawn here by hand in the same style.

Cell layout of a font: MARK rows for dots/breve above, then the body rows,
then DESC rows for the cedilla. body_rows() tells the renderer where the body is.
"""

from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "grafik" / "orijinal" / "base" / "ui"


def _cut(samples, core_idx, rows, span=(0, None)):
    """samples: [(file, text)], text without spaces; returns {char: bool array}."""
    out = {}
    for f, text in samples:
        a = np.isin(np.array(Image.open(SRC / f))[rows[0]:rows[1], span[0]:span[1]], core_idx)
        cols = a.any(0)
        segs, x = [], 0
        while x < len(cols):
            if cols[x]:
                s = x
                while x < len(cols) and cols[x]:
                    x += 1
                segs.append((s, x))
            else:
                x += 1
        if len(segs) != len(text):
            raise ValueError(f"{f}: {len(segs)} parça, {text!r} {len(text)} harf")
        for (s, e), ch in zip(segs, text):
            out.setdefault(ch, a[:, s:e])
    return out


def _g(s):
    return np.array([[c == "#" for c in row] for row in s.strip("\n").split("\n")])


class Font:
    def __init__(self, glyphs, mark, body, desc, space, sp):
        self.mark, self.body, self.desc = mark, body, desc
        self.space, self.sp = space, sp
        self.h = mark + body + desc
        self.glyphs = {}
        for ch, g in glyphs.items():
            self.add(ch, g)

    def add(self, ch, g, top=None):
        """g: body-only array (body rows) unless top is given (full cell rows)."""
        cell = np.zeros((self.h, g.shape[1]), bool)
        if top is None:
            cell[self.mark:self.mark + g.shape[0]] = g
        else:
            cell[top:top + g.shape[0]] = g
        self.glyphs[ch] = cell

    def accent(self, ch, base, mark=None, cedilla=None):
        cell = self.glyphs[base].copy()
        w = cell.shape[1]
        if mark is not None:
            m = _g(mark)
            off = (w - m.shape[1]) // 2
            cell[0:m.shape[0], off:off + m.shape[1]] |= m
        if cedilla is not None:
            m = _g(cedilla)
            off = (w - m.shape[1]) // 2
            r = self.mark + self.body
            cell[r:r + m.shape[0], off:off + m.shape[1]] |= m
        self.glyphs[ch] = cell

    def body_rows(self):
        return self.mark, self.mark + self.body - 1

    def glyph(self, ch):
        if ch == " ":
            return np.zeros((self.h, self.space), bool)
        if ch not in self.glyphs:
            raise KeyError(f"yazı tipinde {ch!r} yok")
        return self.glyphs[ch]


def ship_menu_font():
    """Grey labels above the ship menu icons (playmenu): 7 body rows, 2px stems."""
    samples = [("playmenu-000.png", "SCAN"), ("playmenu-001.png", "STARMAP"),
               ("playmenu-002.png", "DEVICES"), ("playmenu-003.png", "CARGO"),
               ("playmenu-006.png", "NAVIGATE"), ("playmenu-018.png", "FIGHT!"),
               ("playmenu-064.png", "QUIT"), ("playmenu-021.png", "MODULES"),
               ("playmenu-012.png", "LANDER"), ("playmenu-036.png", "FLAGSHIP"),
               ("playmenu-008.png", "ENE.SCAN"), ("playmenu-009.png", "BIO.SCAN")]
    cut = _cut(samples, 115, (1, 8))
    f = Font(cut, mark=2, body=7, desc=1, space=4, sp=1)
    f.add("J", _g("""
....##
....##
....##
....##
##..##
##..##
.####.
"""))
    f.add("K", _g("""
##..##
##.##.
####..
###...
####..
##.##.
##..##
"""))
    f.add("Y", _g("""
##..##
##..##
##..##
.####.
..##..
..##..
..##..
"""))
    f.add("Z", _g("""
######
....##
...##.
..##..
.##...
##....
######
"""))
    f.add("W", _g("""
##...##
##...##
##...##
##.#.##
#######
###.###
##...##
"""))
    f.accent("Ü", "U", mark="##..##")
    f.accent("Ö", "O", mark="##..##")
    f.accent("İ", "I", mark=".##.")
    f.accent("Ğ", "G", mark=".####.")
    f.accent("Ç", "C", cedilla="..##..")
    f.accent("Ş", "S", cedilla="..##..")
    return f


def status_font():
    """Labels of the flagship status panel (CAPTAIN, FUEL, CREW): 5 body rows."""
    f = Font({}, mark=2, body=5, desc=1, space=3, sp=1)
    for rows, span, idx, text in [((3, 8), (2, 61), [242], "CAPTAIN"),
                                  ((31, 36), (4, 58), [142, 174, 206, 238, 253], "FUEL"),
                                  ((110, 115), (18, 44), [100, 179, 145, 243, 177], "CREW")]:
        for ch, g in _cut([("flagshipstatus-000.png", text)], idx, rows, span).items():
            if ch not in f.glyphs:
                f.add(ch, g)
    f.add("K", _g("""
##..##
##.##.
####..
##.##.
##..##
"""))
    f.add("Y", _g("""
##..##
##..##
.####.
..##..
..##..
"""))
    f.add("İ", _g("""
##
..
##
##
##
##
##
"""), top=0)
    return f


MODULE_NAMES = ["PLANET LANDER", "ANTIMAT THRUSTER", "TURNING JETS", "CREW POD", "STORAGE BAY",
                "FUEL TANK", "HIGH-EF FUELSYS", "DYNAMO UNIT", "SHIVA FURNACE", "ION-BOLT GUN",
                "FUSION BLASTER", "HELLBORE CANNON", "TRACKING SYSTEM", "POINT DEFENSE"]


def module_font():
    """Module names in the shipyard (modulesmenu): 5 body rows, 1px strokes."""
    f = Font({}, mark=2, body=5, desc=1, space=3, sp=1)
    for i, name in enumerate(MODULE_NAMES):
        top, bottom = name.split(" ")
        for rows, text in (((0, 5), top), ((6, 11), bottom)):
            for ch, g in _cut([(f"modulesmenu-{i:03d}.png", text)], [123], rows).items():
                if ch not in f.glyphs:
                    f.add(ch, g)
    f.add("Z", _g("""
#####
...#.
..#..
.#...
#####
"""))
    f.accent("Ü", "U", mark=".#.#.")
    f.accent("Ö", "O", mark=".#.#.")
    f.accent("İ", "I", mark="#")
    f.accent("Ğ", "G", mark=".###.")
    f.accent("Ç", "C", cedilla="..#..")
    f.accent("Ş", "S", cedilla="..#..")
    return f


def buy_sell_font():
    """BUY / SELL buttons in the shipyard: 8 body rows, 2px stems, outlined."""
    f = Font({}, mark=0, body=8, desc=0, space=3, sp=1)
    for ch, g in _cut([("modulesmenu-015.png", "SELL")], [204], (1, 9)).items():
        f.add(ch, g)
    f.add("A", _g("""
.#####.
##...##
##...##
##...##
#######
##...##
##...##
##...##
"""))
    f.add("T", _g("""
######
..##..
..##..
..##..
..##..
..##..
..##..
..##..
"""))
    return f


def button_font():
    """Super Melee buttons (SAVE / LOAD / QUIT): the status panel letters, but
    with the dots right above the letter (no free row in the buttons)."""
    base = status_font()
    f = Font({}, mark=1, body=5, desc=1, space=3, sp=1)
    for ch, cell in base.glyphs.items():
        if ch != "İ":
            f.add(ch, cell[base.mark:base.mark + base.body])
    f.add("S", _g("""
.#####
##....
.####.
....##
#####.
"""))
    f.add("İ", _g("""
..##..
######
..##..
..##..
..##..
######
"""), top=0)
    f.add("G", _g("""
.#####
##....
##.###
##..##
.#####
"""))
    f.add(".", _g("""
..
..
..
##
##
"""))
    f.accent("Ü", "U", mark=".#..#.")
    f.accent("Ğ", "G", mark=".####.")
    f.accent("Ç", "C", cedilla="..##..")
    f.accent("Ş", "S", cedilla="..##..")
    return f


def control_font():
    """Player type labels in Super Melee (HUMAN CONTROL...): 7 rows, 1px strokes."""
    f = Font({}, mark=2, body=7, desc=1, space=3, sp=1)
    for frows, samples in (((6, 13), [("meleemenu-001.png", "HUMAN"), ("meleemenu-004.png", "AWESOME"),
                                      ("netplay-000.png", "NETWORK"), ("meleemenu-002.png", "WEAK"),
                                      ("meleemenu-003.png", "GOOD")]),
                           ((17, 24), [("meleemenu-001.png", "CONTROL"), ("meleemenu-004.png", "CYBORG")])):
        for name, text in samples:
            for ch, g in _cut([(name, text)], [197], frows).items():
                if ch not in f.glyphs:
                    f.add(ch, g)
    f.add("I", _g("""
###
.#.
.#.
.#.
.#.
.#.
###
"""))
    f.add("F", _g("""
#######
#......
#......
######.
#......
#......
#......
"""))
    f.add("Z", _g("""
#######
.....#.
....#..
...#...
..#....
.#.....
#######
"""))
    f.accent("İ", "I", mark=".#.")
    f.accent("Ü", "U", mark=".#...#.")
    f.accent("Ö", "O", mark=".#...#.")
    f.accent("Ğ", "G", mark=".#####.")
    f.accent("Ç", "C", cedilla="...#...")
    f.accent("Ş", "S", cedilla="...#...")
    return f


BASE = ROOT / "grafik" / "orijinal" / "base"


def _cut_any(path, rows, idx, text, span):
    a = np.isin(np.array(Image.open(BASE / path))[rows[0]:rows[1], span[0]:span[1]], idx)
    cols = a.any(0)
    segs, x = [], 0
    while x < len(cols):
        if cols[x]:
            s0 = x
            while x < len(cols) and cols[x]:
                x += 1
            segs.append((s0, x))
        else:
            x += 1
    if len(segs) < len(text):
        raise ValueError(f"{path}: {len(segs)} parça, {text!r}")
    return {ch: a[:, s0:e] for (s0, e), ch in zip(segs, text)}


def tiny_status_font():
    """CREW / BATT labels of the melee status panel: 5 rows, 2px, square."""
    f = Font({}, mark=1, body=5, desc=1, space=2, sp=1)
    for path, idx, text in (("ui/status-004.png", [67, 50, 18, 10], "CREW"),
                            ("ui/status-005.png", [116, 84, 52, 10], "BATT")):
        for ch, g in _cut_any(path, (0, 5), idx, text, (0, None)).items():
            f.glyphs.setdefault(ch, None) or f.add(ch, g)
    f.add("K", _g("""
##.##
####.
###..
####.
##.##
"""))
    f.add("P", _g("""
####.
##.##
####.
##...
##...
"""))
    f.add("G", _g("""
#####
##...
##.##
##.##
#####
"""))
    f.add("U", _g("""
##.##
##.##
##.##
##.##
#####
"""))
    f.add("İ", _g("""
##
##
##
##
##
##
"""), top=0)
    f.glyphs["İ"][1] = False                     # one-pixel gap between dot and stem
    f.glyphs["İ"][0] = True
    f.accent("Ü", "U", mark="#...#")
    f.accent("Ç", "C", cedilla=".##.")
    return f


def lander_font():
    """MIN / DAT counters of the lander panel: 5 rows, 2px stems."""
    f = Font({}, mark=2, body=5, desc=1, space=3, sp=1)
    for path, idx, text in (("lander/lander-032.png", [113], "MIN"), ("lander/lander-032.png", [180], "DAT")):
        for ch, g in _cut_any(path, (46, 51), idx, text, (5, 50)).items():
            if ch not in f.glyphs:
                f.add(ch, g)
    st = status_font()
    for ch in "ER":
        f.add(ch, st.glyphs[ch][st.mark:st.mark + st.body])
    f.add("V", _g("""
##..##
##..##
##..##
.####.
..##..
"""))
    f.add("İ", _g("""
##
..
##
##
##
##
##
"""), top=0)
    return f


def orbit_font():
    """ENTERING PLANETARY ORBIT...: 7 rows, 2px stems, wide letters."""
    f = Font({}, mark=2, body=7, desc=1, space=6, sp=2)
    for ch, g in _cut_any("nav/orbitenter-000.png", (4, 11), [80, 77, 75, 73, 71, 70, 68], "ENTERINGPL",
                          (0, 135)).items():
        if ch not in f.glyphs:
            f.add(ch, g)
    f.add("O", _g("""
.######.
##....##
##....##
##....##
##....##
##....##
.######.
"""))
    f.add("L", _g("""
##.....
##.....
##.....
##.....
##.....
##.....
#######
"""))
    f.add("U", _g("""
##....##
##....##
##....##
##....##
##....##
##....##
.######.
"""))
    f.add("Y", _g("""
##....##
##....##
.##..##.
..####..
...##...
...##...
...##...
"""))
    f.add(".", _g("""
..
..
..
..
..
..
##
"""))
    f.accent("Ö", "O", mark=".##..##.")
    f.accent("Ü", "U", mark=".##..##.")
    f.accent("İ", "I", mark="##")
    return f


FONTS = {"kucuk": tiny_status_font, "lander": lander_font, "yorunge": orbit_font,
         "gemi": ship_menu_font, "durum": status_font, "modul": module_font, "al": buy_sell_font,
         "dugme": button_font, "kontrol": control_font}
_cache = {}


def get(name):
    if name not in _cache:
        _cache[name] = FONTS[name]()
    return _cache[name]
