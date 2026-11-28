"""Quality check of the Gemini answers in gemini/cevap_NN.txt.

Works on the answer files only; nothing is written to tr/ and nothing is
packaged. Every translated line is paired with its original line and checked:

  KARAKTER   characters the game fonts do not have (fonts: ASCII + Turkish letters)
  INGILIZCE  line left identical to the English original, or full of English words
  TERIM      English glossary term left in the text, or a glossary term written differently
  AD         a race/character name of the original line is missing from the translation
  YER        placeholders (%s, %d ...), numbers or *asterisks* differ
  UZUN       line much longer than the original (subtitle overflow)
  MENU       setup menu entry longer than the English original
  SOHBET     markdown or chatter left by Gemini

Usage: python kalite.py            -> report to kalite_rapor.txt + summary
       python kalite.py 27 28      -> only those parts
"""

import json
import re
import sys
from collections import Counter, defaultdict

from birlestir import DIR, answer_lines, repair
from cevir import ROOT, check, split_blocks

REPORT = ROOT / "kalite_rapor.txt"

TURKISH = set("çÇşŞöÖüÜğĞİı")
ALLOWED = {chr(c) for c in range(0x20, 0x7F)} | TURKISH | {"\t"}

NAMES = ["Ur-Quan", "Kzer-Za", "Kohr-Ah", "Spathi", "Pkunk", "Yehat", "Shofixti", "Syreen",
         "Chenjesu", "Mmrnmhrm", "Chmmr", "Arilou", "Androsynth", "Mycon", "Ilwrath", "Umgah",
         "VUX", "Orz", "Utwig", "Supox", "Thraddash", "Druuge", "Melnorme", "Zoq", "Fot", "Pik",
         "Slylandro", "Talana", "Fwiffo", "Hayes", "Unzervalt", "Vindicator", "Taalo", "Sa-Matra",
         "Precursor", "Dnyarri", "Sol", "Procyon", "Betelgeuse", "Rigel", "Vega", "Alpha", "Beta",
         "Gamma", "Delta", "Epsilon", "Zeta", "Eta", "Theta", "Kappa", "Lambda", "Omicron",
         "Arcturus", "Androsynth", "Ultron", "Sun Device", "Rainbow", "Hyperwave"]

# English words that should not survive in a finished Turkish line
ENGLISH_TERMS = {
    r"\bCaptain\b": "Kaptan", r"\bCommander\b": "Komutan", r"\bStarbase\b": "Yıldız Üssü",
    r"\bEarthlings?\b": "Dünyalı", r"\bhumans?\b": "İnsan", r"\bhyperspace\b": "hiperuzay",
    r"\bquasispace\b": "kuaziuzay", r"\bflagship\b": "amiral gemisi", r"\blanders?\b": "iniş aracı",
    r"\bradioactives\b": "radyoaktif maddeler", r"\bfuel\b": "yakıt", r"\bcrew\b": "mürettebat",
    r"\bstarmap\b": "yıldız haritası", r"\bslave shield\b": "köle kalkanı",
    r"\bHierarchy\b": "Hiyerarşi", r"\bAlliance\b": "İttifak",
}

# Turkish spellings that differ from the glossary
VARIANTS = {
    r"\bhiper ?uzay": None, r"\bhiper-uzay": "hiperuzay",
    r"\bkuazi[ -]uzay": "kuaziuzay", r"\bquasi ?uzay": "kuaziuzay", r"\bkuazi̇uzay": "kuaziuzay",
    r"\bYıldız üssü": "Yıldız Üssü", r"\byıldız üssü": "Yıldız Üssü", r"\bYıldızüssü": "Yıldız Üssü",
    r"\bUzay ?üssü": "Yıldız Üssü", r"\b[Üü]s(?:sü)? ?[Yy]ıldız": "Yıldız Üssü",
    r"\bÖzgür Yıldız İttifakı": "Özgür Yıldızlar İttifakı",
    r"\bÖzgür Yıldızların İttifakı": "Özgür Yıldızlar İttifakı",
    r"\bHür Yıldızlar": "Özgür Yıldızlar", r"\bHiyerarşisi\b": None,
    r"\bkaynak ünite": "kaynak birimi", r"\bRU\b": "KB",
    r"\bÖnculler|\bÖncüler\b|\bPrekürsör|\bÖncü ırk": "Öncüller",
    r"\bçıkarma aracı|\biniş gemisi|\biniş modülü|\binici\b": "iniş aracı",
    r"\bana gemi": "amiral gemisi", r"\bkomuta gemisi": "amiral gemisi",
    r"\bekip\b|\bekibi": "mürettebat", r"\bkölelik kalkanı|\bköle kubbesi": "köle kalkanı",
    r"\bDünyalılar?\b": None, r"\bdünyalı": "Dünyalı", r"\bdünya'": "Dünya'",
    r"\binsanlar\b|\binsan ırkı": "İnsanlar",
}
VARIANTS = {k: v for k, v in VARIANTS.items() if v}

COMMON_EN = set("""the and you your are is was were have has had that this with for not but what
will would could should they them their there here from about which when where who why how
been being very just know want ship ships we our us my me it its of to in on at be do does did
an as by if or so no yes all any can may must shall such than then these those into out up""".split())

MARKDOWN = re.compile(r"\*\*|^#{1,3} |```|^\s*[-*] \S|(?i:işte çeviri|translation|not:|note:)")
PLACEHOLDER = re.compile(r"%[-+ 0#]*\d*(?:\.\d+)?[a-zA-Z]")
NUMBER = re.compile(r"\d+")


def words(s):
    return re.findall(r"[A-Za-zÇçŞşÖöÜüĞğİı']+", s)


def english_ratio(s):
    ws = [w.lower().strip("'") for w in words(s)]
    if len(ws) < 4:
        return 0
    return sum(w in COMMON_EN for w in ws) / len(ws)


def check_line(no, tag, o, t, menu):
    found = []
    bad = sorted({c for c in t if c not in ALLOWED})
    if bad:
        found.append(("KARAKTER", "fontta yok: " + " ".join(f"{c!r}(U+{ord(c):04X})" for c in bad)))
    if o.strip() and o.strip() == t.strip() and len(words(o)) >= 2 and not menu:
        found.append(("INGILIZCE", "çevrilmemiş"))
    elif english_ratio(t) > 0.35:
        found.append(("INGILIZCE", "İngilizce kelimeler ağır"))
    for pat, tr in ENGLISH_TERMS.items():
        if re.search(pat, t, re.I if pat.islower() else 0) and o.strip() != t.strip():
            found.append(("TERIM", f"İngilizce terim kalmış: {re.search(pat, t, re.I).group(0)} -> {tr}"))
    for pat, tr in VARIANTS.items():
        m = re.search(pat, t)
        if m:
            found.append(("TERIM", f"'{m.group(0)}' -> sözlükte '{tr}'"))
    if Counter(PLACEHOLDER.findall(o)) != Counter(PLACEHOLDER.findall(t)):
        found.append(("YER", f"yer tutucu farklı: {PLACEHOLDER.findall(o)} / {PLACEHOLDER.findall(t)}"))
    elif sorted(NUMBER.findall(o)) != sorted(NUMBER.findall(t)):
        found.append(("YER", f"sayı farklı: {NUMBER.findall(o)} / {NUMBER.findall(t)}"))
    if o.count("*") != t.count("*"):
        found.append(("YER", f"yıldız sayısı {o.count('*')} / {t.count('*')}"))
    if menu:
        if tag in ("#(CHOICES)", "#(SUBTITLES)") or re.fullmatch(r"#\(CAT_\d+_OPTS\)", tag):
            if len(t.strip()) > max(len(o.strip()), 10):
                found.append(("MENU", f"{len(t.strip())} > {len(o.strip())} karakter"))
    elif len(o) >= 20 and len(t) > len(o) * 1.6 and len(t) > 70:
        found.append(("UZUN", f"{len(t)} / {len(o)} karakter"))
    if MARKDOWN.search(t) and not MARKDOWN.search(o):
        found.append(("SOHBET", "markdown ya da açıklama"))
    return found


def main():
    only = {int(a) for a in sys.argv[1:]}
    index = json.loads((DIR / "parcalar.json").read_text(encoding="utf-8"))
    cache = {}
    issues = []
    for p in index:
        if only and p["no"] not in only:
            continue
        key = (p["root"], p["file"])
        if key not in cache:
            raw = (ROOT / p["root"] / p["file"]).read_bytes().decode("utf-8")
            cache[key] = split_blocks(raw.replace("\r\n", "\n").split("\n"))
        orig = cache[key][p["first_block"]:p["last_block"]]
        lines = answer_lines(DIR / f"cevap_{p['no']:02d}.txt", orig[0][0].startswith("#("))
        if lines is None:
            issues.append((p["no"], "-", 0, "BOS", "cevap boş", "", ""))
            continue
        lines = repair(orig, lines)
        problem = check(orig, lines)
        if problem:
            issues.append((p["no"], "-", 0, "BICIM", problem, "", ""))
            continue
        menu = p["file"].endswith("setupmenu.txt")
        for ob, nb in zip(orig, split_blocks(lines)):
            tag = ob[0]
            ol, nl = (ob[1:], nb[1:]) if tag.startswith("#(") else (ob, nb)
            o_all, t_all = "\n".join(ol), "\n".join(nl)
            for n in NAMES:
                if re.search(rf"\b{re.escape(n)}\b", o_all) and not re.search(re.escape(n), t_all, re.I):
                    if n == "Precursor" and "Öncü" in t_all:
                        continue
                    issues.append((p["no"], tag.split("\t")[0], 0, "AD", f"'{n}' blokta yok",
                                   o_all.replace("\n", " / "), t_all.replace("\n", " / ")))
            for i, (o, t) in enumerate(zip(ol, nl), 1):
                for kind, msg in check_line(p["no"], tag.split("\t")[0], o, t, menu):
                    issues.append((p["no"], tag.split("\t")[0], i, kind, msg, o, t))

    out = []
    by_kind = Counter(i[3] for i in issues)
    by_part = defaultdict(Counter)
    for i in issues:
        by_part[i[0]][i[3]] += 1
    out.append("ÖZET: " + ", ".join(f"{k} {v}" for k, v in by_kind.most_common()))
    out.append("")
    for no in sorted(by_part):
        out.append(f"{no:02d}: " + ", ".join(f"{k} {v}" for k, v in by_part[no].most_common()))
    out.append("")
    for no, tag, i, kind, msg, o, t in issues:
        out.append(f"[{no:02d}] {tag} satır {i} | {kind}: {msg}")
        if o or t:
            out.append(f"    EN: {o}")
            out.append(f"    TR: {t}")
    REPORT.write_text("\n".join(out) + "\n", encoding="utf-8")
    print(out[0])
    print(f"Ayrıntı: {REPORT}")


if __name__ == "__main__":
    main()
