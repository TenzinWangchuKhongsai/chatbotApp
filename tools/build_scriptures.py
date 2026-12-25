"""
Builds the scripture files in padho-backend-python/scriptures from the original downloads.
You only need this to update a text: the finished files are part of the project.

Run:  python tools/build_scriptures.py <folder with the downloads> [islam hinduism ...]

Download into that folder:
  quran/quran-uthmani.txt      tanzil.net/pub/download/index.php?quranType=uthmani&outType=txt-2&agree=true
  quran/en.pickthall           tanzil.net/trans/en.pickthall
  bible/engwebp_vpl.zip        ebible.org/Scriptures/engwebp_vpl.zip
  tanakh/hbo_vpl.zip           ebible.org/Scriptures/hbo_vpl.zip
  tanakh/engjps_vpl.zip        ebible.org/Scriptures/engjps_vpl.zip
  gita/verse.json              github.com/gita/gita, data/verse.json
  gita2021/translation.json    the same project at commit 84de81db22: in 2023 the translations were
                               reworded by an AI, so newer versions are not the translator's words
  dhammapada/{en,pli}/*.json   github.com/suttacentral/bilara-data, branch "published", sutta/kn/dhp
  granth/database.sqlite       github.com/shabados/database, release 4.8.7
  gathas/yasna.htm             avesta.org/yasna/yasna.htm

Each line of a finished file is one verse: reference, original, English, theme, author.
Line breaks inside a verse are written as " / ".
"""

import gzip
import html
import json
import re
import sqlite3
import sys
import zipfile
from pathlib import Path

from gurmukhi import to_unicode

TOOLS = Path(__file__).parent
OUTPUT = TOOLS.parent / "padho-backend-python" / "scriptures"

BIBLE_BOOKS = dict(zip(
    "GEN EXO LEV NUM DEU JOS JDG RUT 1SA 2SA 1KI 2KI 1CH 2CH EZR NEH EST JOB PSA PRO ECC SOL ISA JER LAM EZE DAN "
    "HOS JOE AMO OBA JON MIC NAH HAB ZEP HAG ZEC MAL MAT MAR LUK JOH ACT ROM 1CO 2CO GAL EPH PHI COL 1TH 2TH 1TI "
    "2TI TIT PHM HEB JAM 1PE 2PE 1JO 2JO 3JO JUD REV".split(),
    "Genesis|Exodus|Leviticus|Numbers|Deuteronomy|Joshua|Judges|Ruth|1 Samuel|2 Samuel|1 Kings|2 Kings|1 Chronicles|"
    "2 Chronicles|Ezra|Nehemiah|Esther|Job|Psalms|Proverbs|Ecclesiastes|Song of Songs|Isaiah|Jeremiah|Lamentations|"
    "Ezekiel|Daniel|Hosea|Joel|Amos|Obadiah|Jonah|Micah|Nahum|Habakkuk|Zephaniah|Haggai|Zechariah|Malachi|Matthew|"
    "Mark|Luke|John|Acts|Romans|1 Corinthians|2 Corinthians|Galatians|Ephesians|Philippians|Colossians|"
    "1 Thessalonians|2 Thessalonians|1 Timothy|2 Timothy|Titus|Philemon|Hebrews|James|1 Peter|2 Peter|1 John|2 John|"
    "3 John|Jude|Revelation".split("|"),
))

# Typing mistakes in the Sanskrit of gita/gita. Found by comparing all 701 verses with the
# transliteration in the same file; each correction is what the transliteration has.
GITA_CORRECTIONS = [
    ("1:34", "श्चशुराः", "श्वशुराः"), ("2:31", "युद्धाछ्रेयो", "युद्धाच्छ्रेयो"), ("2:33", "चैत्त्वमिमं", "चेत्त्वमिमं"),
    ("9:21", "एव त्रयी", "एवं त्रयी"), ("11:19", "मनन्तवीर्य\n", "मनन्तवीर्य-\n"), ("11:54", "शक्यमहमेवं", "शक्य अहमेवं"),
    ("11:54", "दृष्टुं", "द्रष्टुं"), ("15:4", "मार्गितव्य ", "मार्गितव्यं "),
    ("16:1", "संशुद्धिः ज्ञान", "संशुद्धिर्ज्ञान"), ("17:23", "तत्सदिति", "ॐ तत्सदिति"), ("17:25", "काङ्क्षि", "काङ्क्षिभिः"),
]


def squeeze(text: str) -> str:
    return " ".join(text.split())


def quran(source: Path):
    def verses(name):
        lines = (source / "quran" / name).read_text("utf-8").splitlines()
        return dict(re.match(r"(\d+)\|(\d+)\|(.*)", line).expand(r"\1:\2\t\3").split("\t") for line in lines if "|" in line)

    arabic, english = verses("quran-uthmani.txt"), verses("en.pickthall")
    assert list(arabic) == list(english) and len(arabic) == 6236
    basmala = arabic["1:1"].split()
    rows = []
    for ref, text in arabic.items():
        # The words must stay exactly as Tanzil publishes them. Only the Basmala that opens a
        # chapter gets a line of its own, as in printed copies.
        words = text.split()
        if words[1:4] == basmala[1:4] and words[4:]:
            text = " ".join(words[:4]) + " / " + " ".join(words[4:])
        rows.append((ref, text, english[ref].replace(" $$A", ""), "", ""))
    return rows


def _tidy(text: str) -> str:
    """Purohit Swami's text without verse numbers, editors' notes and quotation marks that have lost their partner."""
    text = squeeze(re.sub(r"^\d+\.\d+\s*|\*|\[.*?\]", "", squeeze(text)))
    text = re.sub("^1 ", "I ", text)  # misread by the scanner
    if text.count('"') % 2:
        text = text.replace('"', "")
    if not re.search(r"(^|[\s(])'", text):
        text = re.sub(r"'(?=[\s,.;)]|$)", "", text)
    return text


def gita(source: Path):
    english = {
        t["verse_id"]: _tidy(t["description"])
        for t in json.loads((source / "gita2021" / "translation.json").read_text("utf-8"))
        if t["authorName"] == "Shri Purohit Swami"
    }
    rows = []
    for verse in json.loads((source / "gita" / "verse.json").read_text("utf-8")):
        ref = f'{verse["chapter_number"]}:{verse["verse_number"]}'
        text = re.sub(r"।*\s*\d+\.\d+\s*।*\s*$", "", verse["text"].strip()) + "॥"
        # Some short i signs were saved before the letter they belong to
        text = re.sub("((?:[क-ह]्)+)ि([क-ह](?:्[क-ह])*)", r"\1\2ि", text)
        for corrected, wrong, right in GITA_CORRECTIONS:
            if ref == corrected:
                assert wrong in text, f"Gita {ref}: {wrong} not found"
                text = text.replace(wrong, right)
        # The source separates the lines of a verse with line breaks, wide gaps or only "।"
        lines = [squeeze(line) for line in re.split(r"\n|\s{3,}|(?<=।)", text) if line.strip()]
        rows.append((ref, " / ".join(lines), english[verse["id"]], "", ""))
    assert len(rows) == 701
    return rows


def _verse_per_line(archive: Path, name: str) -> dict:
    """Reads ebible.org's "verse per line" format: GEN 1:1 In the beginning..."""
    verses = {}
    for line in zipfile.ZipFile(archive).read(name).decode("utf-8-sig").splitlines():
        if match := re.match(r"(\w{3}) (\d+):(\d+) (.+)", line):
            verses[match[1], int(match[2]), int(match[3])] = squeeze(match[4])
    return verses


def bible(source: Path):
    verses = _verse_per_line(source / "bible" / "engwebp_vpl.zip", "engwebp_vpl.txt")
    assert len({book for book, _, _ in verses}) == 66 and len(verses) > 31000
    return [(f"{BIBLE_BOOKS[b]} {c}:{v}", "", text, "", "") for (b, c, v), text in verses.items()]


def tanakh(source: Path):
    hebrew = _verse_per_line(source / "tanakh" / "hbo_vpl.zip", "hbo_vpl.txt")
    english = {}
    for (book, chapter, verse), text in _verse_per_line(source / "tanakh" / "engjps_vpl.zip", "engjps_vpl.txt").items():
        # English Bibles number some verses differently; "(34-16)" in the text gives the Hebrew number.
        # Only the Ten Commandments keep the English numbers, because this Hebrew file uses them too.
        parts = re.split(r"\((\d+)-(\d+)\)\s*", text)
        commandments = (book, chapter) in (("EXO", 20), ("DEU", 5))
        keys = [(book, chapter, verse)] + [
            (book, chapter, verse) if commandments else (book, int(c), int(v)) for c, v in zip(parts[1::3], parts[2::3])
        ]
        for key, part in zip(keys, parts[::3]):
            if part.strip():
                english[key] = squeeze(f"{english.get(key, '')} {part}")

    rows = []
    for (book, chapter, verse), text in hebrew.items():
        text = re.sub(r"\*\S+\s*\(([^)]*)\)", r"\1", text)          # keep the word as it is read, not as it is written
        text = re.sub("[\u0591-\u05af\u05bd\u05bf\u05c0\u034f\u200c\u200d*()]", "", text)  # chant marks
        text = re.sub(r"[\s\xa0]+[פס](?=\s|$)", "", text.strip())    # marks for the end of a paragraph
        # Two ways of chanting the Ten Commandments put two vowels on one letter. Keep the usual one.
        text = re.sub("[\u05b7\u05b8]{2}", "\u05b7", text).replace("נ\u05b8י\u05b7", "נ\u05b8י")
        # This file types the dot of a long o before the vav. Fonts expect it on the vav.
        text = re.sub("\u05b9([\u05bc\u05c1\u05c2]*)ו(?![\u05b0-\u05bc])", "\\1ו\u05b9", text)
        if (book, chapter, verse) in english:
            rows.append((f"{BIBLE_BOOKS[book]} {chapter}:{verse}", squeeze(text), english[book, chapter, verse], "", ""))
    assert len(rows) > 23190
    return rows


def dhammapada(source: Path):
    rows = {}
    for file in (source / "dhammapada" / "en").glob("*.json"):
        english = json.loads(file.read_text("utf-8"))
        pali = json.loads((source / "dhammapada" / "pli" / file.name).read_text("utf-8"))
        for key, text in english.items():
            verse, segment = re.match(r"dhp(\d+):([\d.]+)$", key).groups()
            text = squeeze(re.sub("<[^>]*>", "", text))
            if text and segment.split(".")[0] != "0" and text != "The Sayings of the Dhamma are complete.":
                lines = rows.setdefault(int(verse), ([], []))
                lines[0].append(squeeze(pali.get(key, "")))
                lines[1].append(text)
    assert sorted(rows) == list(range(1, 424))
    return [(str(n), " / ".join(rows[n][0]), " / ".join(rows[n][1]), "", "") for n in sorted(rows)]


def _letters(text: str) -> set:
    """The words without vowel signs, to find a line even if a sign is typed differently."""
    return set(re.sub("[^ਅ-ਹੜਫ਼ਗ਼ਖ਼ਜ਼ੲੳ ]", "", text).split())


def granth(source: Path):
    database = sqlite3.connect(f"file:{source / 'granth' / 'database.sqlite'}?mode=ro", uri=True)
    lines = [
        (ang, re.sub("(Amar|Ram)das", r"\1 Das", writer).replace(" Ji", ""), to_unicode(text))
        for ang, writer, text in database.execute(
            "select l.source_page, w.name_english, l.gurmukhi from lines l join shabads s on s.id = l.shabad_id "
            "join writers w on w.id = s.writer_id where s.source_id = 1 order by l.order_id"
        )
    ]
    assert len(lines) == 60555
    rows = []
    for entry in (TOOLS / "granth_verses.txt").read_text("utf-8").splitlines():
        if entry.startswith("#"):
            continue
        ang, count, opening, theme, english = (part.strip() for part in entry.split("|"))
        words = _letters(opening)
        first = max(
            (i for i, line in enumerate(lines) if line[0] == int(ang)),
            key=lambda i: (len(words & _letters(lines[i][2])), -len(_letters(lines[i][2]))),
        )
        found = len(words & _letters(lines[first][2])) / len(words)
        assert found >= 0.8, f"Ang {ang}: {opening} not found, closest is {lines[first][2]}"
        verse = " / ".join(line[2] for line in lines[first:first + int(count)])
        rows.append((ang, verse, english, theme, lines[first][1]))
    return rows


def gathas(source: Path):
    themes = dict(
        (part.strip() for part in line.split("|")) for line in (TOOLS / "gathas_themes.txt").read_text("utf-8").splitlines()
        if not line.startswith("#")
    )
    page = (source / "gathas" / "yasna.htm").read_text("utf-8")
    rows = []
    for chapter in (*range(28, 35), *range(43, 52), 53):
        part = re.search(rf"<H2 id=y{chapter}>.*?(?=<H2 id=y{chapter + 1}>|<H2>{chapter + 1}\.</H2>|<HR>)", page, re.S)[0]
        part = re.sub(r"<TD CLASS=note>.*?(</TD>|<TD>)|<H2.*?</H2>|/TR>|\[[^\]]*\]", "", part, flags=re.S)
        text = html.unescape(re.sub(r"<(?!P>)[^>]+>", "", part))
        verses = re.findall(r"(?:^|<P>)\s*(\d+)\.\s+(.*?)(?=<P>\s*\d+\.|\Z)", text, re.S)
        assert [int(n) for n, _ in verses] == list(range(1, len(verses) + 1)), f"Yasna {chapter} has gaps"
        for number, verse in verses:
            ref = f"{chapter}:{number}"
            verse = re.sub(r"\s+([,.;:?!])", r"\1", squeeze(verse.replace("<P>", " "))).replace(" -- ", " — ")
            verse = re.sub(r"1([^1]*) 1\. .*", r"\1", verse)  # footnotes
            rows.append((ref, "", verse, themes.pop(ref, ""), ""))
    assert not themes and len(rows) == 238, (themes, len(rows))
    return rows


if __name__ == "__main__":
    downloads = Path(sys.argv[1])
    OUTPUT.mkdir(exist_ok=True)
    texts = {
        "islam": quran, "hinduism": gita, "christianity": bible, "buddhism": dhammapada,
        "judaism": tanakh, "sikhism": granth, "zoroastrianism": gathas,
    }
    for name in sys.argv[2:] or texts:
        rows = texts[name](downloads)
        assert all("\t" not in field and "\n" not in field for row in rows for field in row)
        text = "".join("\t".join(row) + "\n" for row in rows)
        file = OUTPUT / f"{name}.tsv.gz"
        file.write_bytes(gzip.compress(text.encode("utf-8"), mtime=0))  # mtime=0: same input, same file
        print(f"{name:15} {len(rows):6} verses {len(text.encode('utf-8')) // 1024:6} KB, compressed {file.stat().st_size // 1024} KB")
