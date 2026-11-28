# Fixes applied to megamod/tr after every araclar/mm_hizala.py run: (old, new),
# replaced in every Turkish MegaMod file where `old` occurs.
#
# getConstellation / getStarName return their first argument unchanged in a
# normal (not StarSeed) game, so English description text there must be Turkish.
# In a StarSeed game the game puts a star name there instead (no change needed).

FIXES = [
    ('getConstellation("THE CORE", "bomb")', 'getConstellation("MERKEZ", "bomb")'),
    ('getConstellation("Chandrasekhar and Columbae"', 'getConstellation("Chandrasekhar ve Columbae"'),
    ('getConstellation("Lacaille and Krueger"', 'getConstellation("Lacaille ve Krueger"'),
    ('getConstellation("Krueger and Giclas"', 'getConstellation("Krueger ve Giclas"'),
    ('getConstellation("Draconis and Apodis"', 'getConstellation("Draconis ve Apodis"'),
    ('getConstellation("Circini and Chandrasekhar"', 'getConstellation("Circini ve Chandrasekhar"'),
    ('getConstellation("begins with the letter C and ends with"', 'getConstellation("C harfiyle başlayıp"'),
    ('getConstellation("blue star","rainbow 4")', 'getConstellation("mavi yıldız","rainbow 4")'),
    ('getStarName("the Crateris stars", "samatra")', 'getStarName("Crateris yıldızları", "samatra")'),
    ('getConstellation("the long, thin creature who has swallowed the huge beast", "vux beast")',
     'getConstellation("dev canavarı yutmuş olan uzun, ince yaratık", "vux beast")'),
    ('getConstellation("coreward", "utwig")', 'getConstellation("merkez", "utwig")'),
    ('getConstellation("that includes our star, and", "slylandro")',
     'getConstellation("bizim yıldızımızdan ve", "slylandro")'),
    # "the other directly coreward from Procyon": Turkish word order needs the star first
    ('<% comm.swapIfSeeded("doğrudan merkez yönünde, ", "") %><% comm.getConstellation("from", "zoqfot") %>'
     '<% comm.swapIfSeeded(" Procyon", " takımyıldızı yakınında") %>',
     '<% comm.swapIfSeeded("Procyon\'dan ", "") %><% comm.getConstellation("doğrudan merkeze doğru", "zoqfot") %>'
     '<% comm.swapIfSeeded("", " takımyıldızı yakınında") %>'),
    # In-game test (2026-11-28): the status panel label did not fit; same word as the panel picture
    ("#(CREW)\nMÜRETTEBAT\n", "#(CREW)\nEKİP\n"),
    # Box-width check (araclar/sigma.py, 2026-11-28): wider than the box the game draws them in
    ("#(1 DataPlate)\n1 Veri Plakası\n", "#(1 DataPlate)\nVeri Plakası 1\n"),   # device list, 40 px per line
    ("#(2 DataPlate)\n2 Veri Plakası\n", "#(2 DataPlate)\nVeri Plakası 2\n"),
    ("#(3 DataPlate)\n3 Veri Plakası\n", "#(3 DataPlate)\nVeri Plakası 3\n"),
    ("#(Fuel Use:)\nYakıt Tüketimi:\n", "#(Fuel Use:)\nİniş yakıtı:\n"),       # 60 px status box
    ("#(spread:)\nyayılım:\n", "#(spread:)\ndağılım:\n"),                     # right-aligned at x 41
    ("#(crew)\nmürettebat\n", "#(crew)\nekip\n"),                             # PC menu, 54 px
    ("#(LANDER)\n|1|İNİŞ ARACI\n", "#(LANDER)\n|1|İNİŞ\n"),                   # save screen label, 69 px
    # sis.c DrawSaveInfo copies these into byte buffers: TempExt[12], TempNom[10] (with + or -)
    ("#(Extended)\n | Genişletilmiş\n", "#(Extended)\n | Geniş\n"),
    ("#(Nomad)\n | Göçebe\n", "#(Nomad)\n | Göç\n"),
    ("Çatışmada üç yakınlaştırma seviyesi arasında geçiş yapar.",            # settings help, screen width
     "Çatışmada üç yakınlaştırma düzeyi arasında geçiş yapar."),
]
