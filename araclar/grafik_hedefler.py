"""Which interface images carry English text, and what to write instead.

Each entry: file, Turkish text (string or list of lines), the palette indices
of the old text (erase), the main text colour (core), effects that rebuild the
look, and the game font used for the letters.
"""

# ship menu icons: grey letters with a light edge up-left. The text moves down
# one row (rows 8-9 are free) so dots of Ü Ö İ Ğ fit in row 0.
PM = dict(erase=[115, 202], core=115, effects=[("shift", -1, -1, 202)],
          font="@gemi", box=(0, 0, 58, 10), bg=0, bottom=8)

PLAYMENU_TEXT = {
    0: "TARA", 1: "HARİTA", 2: "CİHAZLAR", 3: "KARGO", 4: "FİLO", 5: "OYUN",
    6: "SEYİR", 7: "MİNERAL", 8: "ENERJİ", 9: "BİYOLOJİ", 10: "GERİ",
    11: "OTOTARA", 12: "İNİŞ", 13: "KAYDET", 14: "YÜKLE", 64: "ÇIKIŞ",
    15: "AYARLAR", 16: "GERİ", 17: "KONUŞ", 18: "SAVAŞ!", 19: "OYUN",
    20: "YAKIT", 21: "MODÜLLER", 22: "OYUN", 23: "GERİ", 24: "FİLO",
    25: "OYUN", 26: "GERİ", 27: "SESLİ", 28: "SESSİZ", 29: "MÜZİKLİ",
    30: "MÜZİKSİZ", 31: "SAVAŞ", 32: "SAVAŞ", 33: "SAVAŞ", 34: "SAVAŞ",
    35: "KAPTAN", 36: "ANA GEMİ", 37: "GERİ",
}

# red words inside the combat-mode icons, same letters, dark edge left and above;
# the blue background behind them comes from the empty QUIT icon
COMBAT_INNER = dict(erase=[180, 72], core=180, font="@gemi", box=(7, 16, 50, 26), bottom=7,
                    effects=[("shift", -1, 0, 72), ("shift", 0, -1, 72)], bg_from="playmenu-064.png")

TARGETS = {
    "base/ui/playmenu.ani": [
        dict(PM, file=f"playmenu-{i:03d}.png", text=t) for i, t in PLAYMENU_TEXT.items()
    ] + [dict(COMBAT_INNER, file="playmenu-031.png", text="İNSAN")]
      + [dict(COMBAT_INNER, file=f"playmenu-{i:03d}.png", text="SİBORG", bottom=8) for i in (32, 33, 34)],
}

# flagship status panel: CAPTAIN (one colour), FUEL and CREW (colour changes per row).
# The game writes FUEL and CREW itself (game strings) on top of the picture, so
# those two labels are only erased; a redrawn word would show twice.
TARGETS["base/ui/flagshipstatus.ani"] = [
    dict(file="flagshipstatus-000.png", text="KAPTAN", font="@durum", erase=[242], core=242,
         box=(2, 2, 61, 13), bottom=5, bg=183),
    dict(file="flagshipstatus-000.png", text=" ", font="@durum",
         erase=[142, 174, 206, 238, 253], core=142, box=(4, 31, 58, 36), bottom=4, bg=22,
         core_rows={31: 142, 32: 174, 33: 206, 34: 238, 35: 253}),
    dict(file="flagshipstatus-000.png", text=" ", font="@durum",
         erase=[100, 179, 145, 243, 177], core=100, box=(18, 110, 44, 115), bottom=4, bg=22,
         core_rows={110: 100, 111: 179, 112: 145, 113: 243, 114: 177}),
]

# shipyard module names: thin letters with a dark column on the left. Two extra
# rows are added on top of the image (hotspot moves too) for the dots of line 1.
MODULE_TEXT = [["İNİŞ", "ARACI"], ["ANTİMADDE", "İTİCİ"], ["DÖNÜŞ", "JETLERİ"], ["EKİP", "BÖLMESİ"],
               ["DEPO", "BÖLMESİ"], ["YAKIT", "TANKI"], ["VERİMLİ", "YAKIT"], ["DİNAMO", "ÜNİTESİ"],
               ["SHIVA", "FIRINI"], ["İYON-IŞIN", "TOPU"], ["FÜZYON", "BLASTER"], ["HELLBORE", "TOPU"],
               ["TAKİP", "SİSTEMİ"], ["NOKTA", "SAVUNMA"]]
TARGETS["base/ui/modulesmenu.ani"] = [
    dict(file=f"modulesmenu-{i:03d}.png", text=t, font="@modul", erase=[123, 48], core=123,
         effects=[("shift", -1, 0, 48)], box=(0, 0, 56, 11), bottom=10, bg=0, grow_top=True)
    for i, t in enumerate(MODULE_TEXT)
]
TARGETS["base/ui/modulesmenu.ani"] += [
    dict(file="modulesmenu-014.png", text="AL", font="@al", erase=[195, 83], core=195,
         effects=[("outline4", 83)], bg=0, bottom=8, cx=12.5),
    dict(file="modulesmenu-015.png", text="SAT", font="@al", erase=[204, 86], core=204,
         effects=[("outline4", 86)], bg=0, bottom=8, cx=16),
]

# Super Melee: player type labels (thin outlined letters), buttons and overlays
KIND = {"HUMAN": ["İNSAN", "OYUNCU"], "WEAK": ["ZAYIF", "SİBORG"], "GOOD": ["İYİ", "SİBORG"],
        "AWESOME": ["MÜTHİŞ", "SİBORG"], "NETWORK": ["AĞ", "OYUNCU"]}
_ctl = []
for i in range(1, 17):
    kind = ["HUMAN", "WEAK", "GOOD", "AWESOME"][(i - 1) % 4]
    bg, edge, core = (40, 98, 197) if i <= 4 or 9 <= i <= 12 else (104, 162, 229) if i <= 8 else (104, 130, 229)
    _ctl.append(dict(file=f"meleemenu-{i:03d}.png", text=KIND[kind], bg=bg, erase=[edge, core], core=core,
                     effects=[("outline4", edge)], font="@kontrol", bottom=23, pitch=11))
for i, (bg, edge, core) in enumerate([(40, 98, 197), (104, 162, 229), (40, 98, 197), (104, 130, 229)]):
    _ctl.append(dict(file=f"netplay-{i:03d}.png", text=KIND["NETWORK"], bg=bg, erase=[edge, core], core=core,
                     effects=[("outline4", edge)], font="@kontrol", bottom=23, pitch=11))

BTN = dict(font="@dugme", erase=[160], core=160, bg=83, bottom=5, cx=19.5)
_btn = [dict(BTN, file="meleemenu-000.png", text="KAYIT", box=(266, 58, 306, 65)),
        dict(BTN, file="meleemenu-000.png", text="YÜKLE", box=(266, 68, 306, 75)),
        dict(BTN, file="meleemenu-000.png", text="YÜKLE", box=(266, 146, 306, 153)),
        dict(BTN, file="meleemenu-000.png", text="KAYIT", box=(266, 156, 306, 163)),
        dict(BTN, file="meleemenu-000.png", text="ÇIKIŞ", box=(266, 216, 306, 223))]
for i in range(17, 25):
    word = "YÜKLE" if i in (17, 19, 22, 24) else "KAYIT"
    col = 160 if i in (17, 18, 21, 22) else 236
    _btn.append(dict(BTN, file=f"meleemenu-{i:03d}.png", text=word, erase=[col], core=col,
                     bottom=4, cx=17.5, clip=True))
for i, col in ((29, (138, 138, 138)), (30, (248, 224, 0))):
    _btn.append(dict(BTN, file=f"meleemenu-{i:03d}.png", text="ÇIKIŞ", erase=[col], core=col,
                     bg=(87, 87, 87), bottom=4, cx=17.5))

TARGETS["base/ui/meleemenu.ani"] = _ctl + _btn

# BATTLE! icons: same letters as the ship menu, colour changes per row, dark outline
for i, (edge, bg, grad) in ((25, (17, 0, [145, 177, 209, 196, 219, 219, 219])),
                            (26, (49, 40, [177, 209, 241, 228, 251, 251, 251]))):
    rows = {55 + k: v for k, v in enumerate(grad)}
    rows[62] = grad[-1]
    TARGETS["base/ui/meleemenu.ani"].append(
        dict(file=f"meleemenu-{i:03d}.png", text="SAVAŞ!", font="@gemi", erase=[edge] + grad, core=grad[0],
             core_rows=rows, effects=[("outline4", edge)], box=(4, 52, 60, 63), paint_box=(4, 50, 60, 63),
             bg=bg, bottom=9, cx=28))

# ship picking panel: vertical words, light column on the left
PICK = dict(file="meleemenu-027.png", font="@gemi", erase=[115, 64], core=115, effects=[("shift", -1, 0, 64)],
            bg=83, vertical=True, pitch=9, top=2)
TARGETS["base/ui/meleemenu.ani"] += [
    dict(PICK, text="GEMİ SEÇ", box=(0, 19, 45, 98), cx=8.5),
    dict(PICK, text="BİLGİ", box=(100, 19, 127, 98), cx=18),
]

# fleet loading window: button hints along the bottom
HINT = dict(file="meleemenu-028.png", font="@gemi", erase=[130], core=130, bg=66, bottom=6, align="left")
TARGETS["base/ui/meleemenu.ani"] += [
    dict(HINT, text="YÜKLE", box=(20, 164, 62, 171)),
    dict(HINT, text="İPTAL", box=(79, 164, 139, 171)),
    dict(HINT, text="KAYDIR", box=(162, 164, 240, 171)),
]

# melee status panel: CREW / BATT (colour per row; one row added above and below)
TARGETS["base/ui/status.ani"] = [
    dict(file="status-004.png", text="EKİP", font="@kucuk", erase=[67, 50, 18, 10], core=67,
         core_rows={0: 67, 1: 50, 2: 18, 3: 10, 4: 10}, bg=0, bottom=4, cx=10.5, grow_top=True, grow_bottom=True),
    dict(file="status-005.png", text="GÜÇ", font="@kucuk", erase=[116, 84, 52, 10], core=116,
         core_rows={0: 116, 1: 84, 2: 52, 3: 10, 4: 10}, bg=0, bottom=4, cx=10, grow_top=True, grow_bottom=True),
]

# lander panel counters
TARGETS["base/lander/lander.ani"] = [
    dict(file="lander-032.png", text="MİN", font="@lander", erase=[113], core=113, bg=27,
         box=(4, 40, 28, 51), bottom=10),
    dict(file="lander-032.png", text="VERİ", font="@lander", erase=[180], core=180, bg=27,
         box=(27, 40, 50, 51), bottom=10),
]

# "entering planetary orbit" over the planet glow (background rebuilt from the row)
_orb = [80, 77, 75, 73, 71, 70, 68]
TARGETS["base/nav/orbitenter.ani"] = [
    dict(file="orbitenter-000.png", text=["YÖRÜNGEYE", "GİRİLİYOR..."], font="@yorunge", erase=_orb,
         core=80, core_rows={**{4 + k: v for k, v in enumerate(_orb)}, **{15 + k: v for k, v in enumerate(_orb)}},
         bg="row", bottom=21, pitch=11, cx=120.5),
]

# pause banners
TARGETS["base/ui/activity.ani"] = [
    dict(file="activity-000.png", text="DURAKLATILDI", font="@gemi", erase=[64], core=64, bg=115,
         box=(2, 2, 110, 13), bottom=8),
    dict(file="activity-001.png", text=["ÇIKIŞ İÇİN", "BASIN"], font="@gemi", erase=[64], core=64, bg=115,
         box=(2, 2, 70, 24), bottom=19, pitch=11),
]

# shipyard: "no room for landers" and the escape pod caption
_green = dict(font="@modul", erase=[228, 132], core=228, effects=[("corners", 132)])
TARGETS["base/ui/outfitmodules.ani"] = [
    dict(_green, file="outfitmodules-055.png", text="İNİŞ ARACINA YER YOK", bg=15, box=(0, 9, 160, 29), bottom=12),
    dict(_green, file="outfitmodules-055.png", text=["KAÇIŞ", "KAPSÜLÜ"], bg=0, box=(160, 38, 207, 50), top=1, cx=23,
         grow_bottom=True),
]

# cargo pictures: amplified Precursor bomb and escape pod captions
TARGETS["base/ui/playmenu.ani"] += [
    dict(file="playmenu-058.png", text=["GÜÇLÜ", "ÖNCÜL", "BOMBASI"], font="@modul",
         erase=[242, 163, 147, 146, 210, 3, 35], core=242, effects=[("corners", 163)], bg=10,
         box=(0, 32, 70, 50), bottom=17),
    dict(file="playmenu-058.png", text=["KAÇIŞ", "KAPSÜLÜ"], font="@modul", erase=[242, 163, 18], core=242,
         effects=[("corners", 163)], bg=10, box=(0, 110, 70, 125), top=1),
]

# glowing captions: "no limit", "empty slot"
TARGETS["base/ui/playmenu.ani"] += [
    dict(file="playmenu-059.png", text="SINIRSIZ", font="@gemi", erase=[232, 104, 72, 40], core=232,
         effects=[("ring", 3, 40), ("ring", 2, 72), ("ring", 1, 104)], bg=10, bottom=11),
    dict(file="playmenu-060.png", text=["BOŞ", "YUVA"], font="@gemi", erase=[177, 81, 49, 17], core=177,
         effects=[("ring", 3, 17), ("ring", 2, 49), ("ring", 1, 81)], bg=10, bottom=27, pitch=11,
         box=(60, 50, 182, 85)),
]

# striped captions (magenta letters over three blue lines)
def _stripe(file, text, top, box, grow=False):
    return dict(file=file, text=text, font="@gemi", erase=[177], core=177, bg=10,
                bg_rows={top + 1: 168, top + 3: 136, top + 5: 72}, box=box, bottom=top + 6 - box[1],
                grow_top=grow)

TARGETS["base/ui/playmenu.ani"] += [
    _stripe("playmenu-061.png", "OYUN KAYDET", 0, (0, 0, 90, 7)),
    _stripe("playmenu-062.png", "OYUN YÜKLE", 0, (0, 0, 90, 7), grow=True),
    _stripe("playmenu-063.png", "KARGO", 4, (11, 0, 80, 12)),
    _stripe("playmenu-063.png", "CİHAZLAR", 4, (158, 0, 230, 12)),
    _stripe("playmenu-063.png", "İNİŞ ARACI", 75, (11, 71, 80, 83)),
    _stripe("playmenu-063.png", "K.B.", 86, (158, 82, 230, 94)),
    _stripe("playmenu-063.png", "KREDİ", 110, (158, 106, 230, 118)),
]

# network buttons ("NET...")
for _i, _col in ((4, (138, 138, 138)), (5, (248, 224, 0))):
    TARGETS["base/ui/meleemenu.ani"].append(
        dict(file=f"netplay-{_i:03d}.png", text="AĞ...", font="@dugme", erase=[_col], core=_col, bg=(87, 87, 87),
             box=(1, 1, 41, 8), bottom=5, align="left", left=2))
