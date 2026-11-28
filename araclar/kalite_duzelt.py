"""Apply the quality-check fixes to gemini/cevap_NN.txt (backup: gemini/yedek-kalite).

Automatic fixes on every line:
  - leading/trailing spaces of the original line are restored (sentence pieces the
    game glues together, indented lander/probe text)
  - characters the fonts lack: â î û -> a i u, em dash -> " -- ", stray Cyrillic e
  - name typos (Melnorne -> Melnorme)
Manual fixes: OVERRIDES below, worked out from the game source (construct_response
order: commander name, alliance name, ship name, numbers).

Also fixes the font characters in the already written tr/ files.
Each answer file is rewritten in its repaired form (one line per original line).

Usage: python kalite_duzelt.py
"""

import json
import re
import shutil

from birlestir import DIR, answer_lines, repair
from cevir import OUT_ROOT, ROOT, check, split_blocks

CHAR_FIX = str.maketrans({"â": "a", "Â": "A", "î": "i", "Î": "I", "û": "u", "Û": "U",
                          "е": "e"})
WORD_FIX = {"Melnorne": "Melnorme", "Mohorovičić": "Mohorovichic"}
RACES = ("Ur-Quan|Kzer-Za|Kohr-Ah|Spathi|Pkunk|Yehat|Shofixti|Syreen|Chenjesu|Mmrnmhrm|Chmmr|"
         "Arilou|Androsynth|Mycon|Ilwrath|Umgah|VUX|Orz|Utwig|Supox|Thraddash|Druuge|Melnorme|"
         "Slylandro|Zoq-Fot-Pik")

ALLIANCE = {"name_2": "Uzaylı Uluslar Birliği", "name_40": "Yüce ", "name_41": " İmparatorluğu"}

# (part, tag) -> {line number in block body (1-based): new text}
OVERRIDES = {
    (2, "NEED_MORE_CREDIT1"): {1: " Kredi daha gerekiyor."},
    (4, "name_2"): {1: ALLIANCE["name_2"] + "!"},
    (4, "name_40"): {1: ALLIANCE["name_40"]},
    (4, "name_41"): {1: ALLIANCE["name_41"] + "!"},
    (5, "we_are_vindicator0"): {1: "Biz, "},
    (5, "we_are_vindicator1"): {1: " amiral gemisi "},
    (5, "we_are_vindicator2"): {1: " olarak Dünya'dan geldik. Niyetiniz nedir?"},
    (7, "name_2"): {1: ALLIANCE["name_2"] + "'nin"},
    (7, "name_40"): {1: ALLIANCE["name_40"]},
    (7, "name_41"): {1: ALLIANCE["name_41"] + "'nun"},
    (9, "we_are_us0"): {1: "Ben "},
    (9, "we_are_us1"): {1: ", Dünya yıldız gemisi "},
    (9, "we_are_us2"): {1: " kaptanı. Siz de nesiniz böyle?"},
    (14, "we_are_vindicator1"): {1: ", "},
    (14, "we_are_vindicator2"): {1: " komutanı."},
    (16, "i_am_captain1"): {1: ", "},
    (16, "i_am_captain2"): {1: " adına, amiral gemisi "},
    (16, "i_am_captain3"): {1: " güvertesinden sesleniyorum. Saldırıyı derhal kesin!"},
    (17, "from_alliance0"): {1: "Biz "},
    (17, "from_alliance1"): {1: " olarak Dünya'dan geliyoruz."},
    (17, "FROM_SUPOX"): {1: "Biz Supox Utricularia olarak Dünya'dan geliyoruz."},
    (19, "we_are_vindicator1"): {1: ", "},
    (19, "we_are_vindicator2"): {1: " adına konuşuyorum. Lütfen yanıt verin."},
    (22, "we_are_vindicator1"): {1: ", amiral gemisi "},
    (22, "we_are_vindicator2"): {1: " komutanı."},
    (22, "WELCOME_VINDICATOR1"): {1: ", yıldız gemisi "},
    (22, "WELCOME_VINDICATOR2"): {1: " komutanı."},
    (24, "we_are_vindicator2"): {1: " komutanı. Mesajlarınızı çevirmekte biraz zorluk yaşıyoruz."},
    (26, "we_vindicator2"): {1: " komutanı. Yanıtınız nedir?"},
    (31, "name_2"): {1: ALLIANCE["name_2"] + " "},
    (31, "name_40"): {1: ALLIANCE["name_40"]},
    (31, "name_41"): {1: ALLIANCE["name_41"] + " "},
    (31, "the_slave_empire0"): {1: "Adı `Görkemli "},
    (31, "the_slave_empire1"): {1: " Köle İmparatorluğu' olacak!"},
    (36, "i_am_captain0"): {1: "Ben "},
    (36, "i_am_captain1"): {1: ", yıldız gemisi "},
    (36, "i_am_captain2"): {1: " kaptanı."},
    (38, "i_demand_you_ally_homeworld1"): {1: ", "},
    (38, "i_demand_you_ally_homeworld2"): {1: " temsilcisi ve "},
    (38, "i_demand_you_ally_homeworld3"): {1: " komutanı olarak, İnsan türünün müttefikleri sıfatıyla "
                                              "görevlerinizi yerine getirmenizi talep ediyorum!"},
    (43, "we_are_vindicator0"): {1: "Ben yıldız gemisi "},
    (43, "we_are_vindicator1"): {1: " kaptanıyım. Umgah liderleriyle Ur-Quan Hiyerarşisini devirmek "
                                    "hakkında barışçıl bir görüşme yapmaya geldik."},
    (45, "we_are_vindicator1"): {1: ", yıldız gemisi "},
    (45, "we_are_vindicator2"): {1: " kaptan vekili. Lütfen yanıt verin."},
    # setup menu: labels must fit the menu boxes
    (47, "SUBTITLES"): {2: "Grafik Ayarları", 3: "Ses Ayarları", 4: "3do/PC Ayarları",
                        5: "Kaynak Ayarları", 6: "Kontroller", 7: "Gelişmiş Ayarlar",
                        8: "Tuş Ayarları"},
    (47, "CHOICES"): {2: "Tampon Kullan?", 3: "Ölçekleme", 4: "Çizgi Efekti", 6: "Yazı Tipi",
                      12: "Ara Sahne", 14: "Savaş Kamerası"},
    (47, "CAT_7_OPTS"): {1: "Sayfalı"},
}
for _no in (13, 16, 17, 20, 38):
    for _tag, _text in ALLIANCE.items():
        OVERRIDES[(_no, _tag)] = {1: _text}


def fix_chars(t):
    t = t.translate(CHAR_FIX)
    if "—" in t:
        lead = t[: len(t) - len(t.lstrip())]
        t = lead + re.sub(r"\s*—\s*", " -- ", t.lstrip()).strip(" ") + (" " if t.endswith(" ") else "")
    for a, b in WORD_FIX.items():
        t = t.replace(a, b)
    # ship class names stay in English: Dretnotunu -> Dreadnought'unu
    t = re.sub(r"Dretnot'?([a-zçğıöşü']*)",
               lambda m: "Dreadnought" + ("'" + m.group(1).replace("'", "") if m.group(1) else ""), t)
    # race name + plural suffix always with an apostrophe: Ur-Quanlar -> Ur-Quan'lar
    t = re.sub(rf"\b({RACES})(l[ae]r)", r"\1'\2", t)
    t = t.replace("Thraddash'ler", "Thraddash'lar")
    return t


def edge_spaces(o, t):
    if not o.strip() or not t.strip():
        return t
    lead = o[: len(o) - len(o.lstrip(" "))]
    trail = o[len(o.rstrip(" ")):]
    return lead + t.strip(" ") + trail


def main():
    backup = DIR / "yedek-kalite"
    if not backup.exists():
        backup.mkdir()
        for f in DIR.glob("cevap_*.txt"):
            shutil.copy2(f, backup / f.name)

    index = json.loads((DIR / "parcalar.json").read_text(encoding="utf-8"))
    cache, used, changed = {}, set(), 0
    for p in index:
        key = (p["root"], p["file"])
        if key not in cache:
            raw = (ROOT / p["root"] / p["file"]).read_bytes().decode("utf-8")
            cache[key] = split_blocks(raw.replace("\r\n", "\n").split("\n"))
        orig = cache[key][p["first_block"]:p["last_block"]]
        path = DIR / f"cevap_{p['no']:02d}.txt"
        lines = repair(orig, answer_lines(path, orig[0][0].startswith("#(")))
        out = []
        for ob, nb in zip(orig, split_blocks(lines)):
            is_tag = ob[0].startswith("#(")
            tag = ob[0].split("\t")[0][2:-1] if is_tag else None
            if is_tag:
                out.append(nb[0])
            body_o, body_n = (ob[1:], nb[1:]) if is_tag else (ob, nb)
            fixes = OVERRIDES.get((p["no"], tag), {})
            if fixes:
                used.add((p["no"], tag))
            for i, t in enumerate(body_n, 1):
                o = body_o[i - 1] if i <= len(body_o) else ""
                new = fixes[i] if i in fixes else edge_spaces(o, fix_chars(t))
                out.append(new)
        problem = check(orig, out)
        if problem:
            print(f"{p['no']:02d}: düzeltme sonrası BOZUK ({problem}), dosyaya yazılmadı")
            continue
        old = path.read_text(encoding="utf-8-sig")
        text = "\n".join(out) + "\n"
        if text != old:
            path.write_text(text, encoding="utf-8")
            changed += 1
    missing = set(OVERRIDES) - used
    if missing:
        print("Bulunamayan elle düzeltmeler:", sorted(missing))
    print(f"{changed} cevap dosyası güncellendi (yedek: {backup.relative_to(ROOT)}).")

    for f in OUT_ROOT.rglob("*.txt"):
        s = f.read_bytes().decode("utf-8")
        n = "\n".join(fix_chars(l) for l in s.split("\n"))
        if n != s:
            f.write_bytes(n.encode("utf-8"))
            print(f"karakter düzeltildi: {f.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
