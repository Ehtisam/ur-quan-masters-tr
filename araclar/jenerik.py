"""Turkish credits roll and joystick name-entry letters.

- orijinal/base/cutscene/credits/credits.txt -> tr/... with the captions and
  role names translated (people's names, company names and URLs stay).
  Size-17 captions use the pt17 font, which only has capital letters.
- orijinal/base/ui/joyalpha.txt -> tr/... with the Turkish letters added to the
  joystick alphabet (in Turkish alphabet order) and the case pairs Ç/ç Ğ/ğ Ö/ö
  Ş/ş Ü/ü added to the registers. I/i stay paired as in English names.

Usage: python araclar/jenerik.py   (then python araclar/paketle.py)
"""

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

CREDITS = {
    "The Ur-Quan Masters port": "The Ur-Quan Masters uyarlaması",
    "CREW": "EKİBİ",
    "17 C CORE TEAM": "17 C ÇEKİRDEK EKİP",
    "17 C ADDITIONAL PROGRAMMING": "17 C EK PROGRAMLAMA",
    "17 C MUSIC REMIXERS": "17 C MÜZİK REMİKSLERİ",
    "17 C ADDITIONAL ARTWORK": "17 C EK GÖRSELLER",
    "17 C OTHER CONTRIBUTIONS": "17 C DİĞER KATKILAR",
    "17 C EXTERNAL LIBRARIES": "17 C HARİCİ KÜTÜPHANELER",
    "(Text Editing)": "(Metin Düzenleme)",
    "(3DO internals)": "(3DO iç yapısı)",
    "(ADPCM basis from MPlayer": "(DUK sesi için MPlayer'dan",
    "  used for DUK audio)": "  alınan ADPCM temeli)",
    "(additional slides)": "(ek slaytlar)",
    "Jean-loup Gailly and Mark Adler": "Jean-loup Gailly ve Mark Adler",
    "Original Game": "Orijinal Oyunun",
    "ORIGINAL PROGRAMMING": "ORİJİNAL PROGRAMLAMA",
    "& TECHNOLOGY": "VE TEKNOLOJİ",
    "GAME DESIGN & FICTION": "OYUN TASARIMI VE KURGU",
    "3DO PROGRAMMING": "3DO PROGRAMLAMA",
    "PRODUCER (3DO Version)": "YAPIMCI (3DO Sürümü)",
    "3DO PRODUCTION": "3DO YAPIMI",
    "PRODUCER (PC/DOS Version)": "YAPIMCI (PC/DOS Sürümü)",
    "STARRING THE VOICES OF:": "SESLENDİRENLER:",
    "Alex Bennett\t Starbase": "Alex Bennett\t Yıldız Üssü",
    "\tCommander": "\tKomutan",
    "\tTalking Pet": "\tKonuşan Evcil Hayvan",
    "Brad Van Tighem\tSlylandro Speaker": "Brad Van Tighem\tSlylandro Sözcüsü",
    "840-AV\tSlylandro Probe": "840-AV\tSlylandro Sondası",
    "Paul II, Paul III\tVictory Sequence": "Paul II, Paul III\tZafer Sahnesi",
    "& Devin Reiche": "ve Devin Reiche",
    "VOICE EFFECTS": "SES EFEKTLERİ",
    "VOICE EDITING": "SES KURGUSU",
    "ART AND ANIMATION": "ÇİZİM VE ANİMASYON",
    "ADDITIONAL WRITING": "EK METİNLER",
    "MUSIC": "MÜZİK",
    "3D CINEMAGRAPHICS": "3B SİNEMATİK GRAFİKLER",
    'TrueMotion(R) "S" Video Compression': 'TrueMotion(R) "S" Video Sıkıştırma',
    "by The Duck Corporation ": "The Duck Corporation ",
    "PRODUCT MARKETING MANAGER": "ÜRÜN PAZARLAMA MÜDÜRÜ",
    "(3DO Version)": "(3DO Sürümü)",
    "3DO TESTERS": "3DO TEST EKİBİ",
    "PC/DOS TESTERS": "PC/DOS TEST EKİBİ",
    "SPECIAL THANKS TO": "TEŞEKKÜRLER",
    "PAUL'S FOUNDATION": "PAUL'UN TEMELİ",
    "and Arianna": "ve Arianna",
    "GOT US 86'ED OUT OF A": "BİZİ LAS VEGAS'TA BİR",
    "RESTAURANT IN LAS VEGAS": "RESTORANDAN KOVDURDU",
    "(WE LOVE HER ANYWAY) ": "(YİNE DE ONU SEVİYORUZ) ",
    "THE END": "SON",
}

JOY = {
    " ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789.,-!?&()":
        " ABCÇDEFGĞHIİJKLMNOÖPQRSŞTUÜVWXYZ0123456789.,-!?&()",
    "ABCDEFGHIJKLMNOPQRSTUVWXYZ": "ABCDEFGHIJKLMNOPQRSTUVWXYZÇĞÖŞÜ",
    "abcdefghijklmnopqrstuvwxyz": "abcdefghijklmnopqrstuvwxyzçğöşü",
}


def convert(rel, table):
    src = ROOT / "orijinal" / rel
    dst = ROOT / "tr" / "orijinal" / rel
    text = src.read_bytes().decode("utf-8")
    nl = "\r\n" if "\r\n" in text else "\n"
    lines = text.split(nl)
    used = set()
    for i, line in enumerate(lines):
        if line.startswith("#("):
            continue
        if line in table:
            lines[i] = table[line]
            used.add(line)
    missing = [k for k in table if k not in used]
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_bytes(nl.join(lines).encode("utf-8"))
    print(f"{rel}: {len(used)} lines translated" + (f", NOT FOUND: {missing}" if missing else ""))


if __name__ == "__main__":
    convert("base/cutscene/credits/credits.txt", CREDITS)
    convert("base/ui/joyalpha.txt", JOY)
