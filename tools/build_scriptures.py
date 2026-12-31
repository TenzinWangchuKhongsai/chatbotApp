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
  jain_ia/sbe45.txt, sbe22.txt archive.org, items gainastras02jaco and gainastras01aco, full text
  jain_tatt/tatt1.txt          archive.org, item in.ernet.dli.2015.484769, full text
  science/<PubMed number>.json europepmc.org REST search, resultType=core, one record per file
  usgov/<name>.html            the pages listed in PUBLIC_PAGES below
  quranenc/<key>.zip           quranenc.com, SQLite downloads, keys in QURAN_TRANSLATIONS below
  irv/<id>_vpl.zip             ebible.org/Scriptures/<id>_vpl.zip, ids in BIBLE_TRANSLATIONS below
  gandhi_gu/pages.json         gu.wikisource.org, "Anashakti Yog.pdf", {page number: text}
  bharati_ta/pages.json        ta.wikisource.org, Bharati's Bhagavad Gita, {chapter title: text}
  tazkirul/en.json             api.quran.com, tafsir 817, [[verse, html], ...]
  tyndale/complete.json        bible.helloao.org/api/c/tyndale/complete.json
  rashi/en.json                sefaria.org API v3, "Rashi Chumash, Metsudah Publications, 2009"
  gita_comm/sastri1901.txt     archive.org, item bhagavadgitawith00maharich, full text

Each line of a finished file is one verse: reference, original, English, theme, author, and for the two
books that come from many sources: who wrote it, link. Line breaks inside a verse are written as " / ".
<book>.<language>.tsv.gz holds a translation (reference, text, footnotes), <book>.notes.tsv.gz a commentary.
"""

import gzip
import html
import json
import re
import sqlite3
import sys
import tempfile
import zipfile
from difflib import SequenceMatcher
from pathlib import Path

from latin import arabic, hebrew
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


def _granth(source: Path):
    """All lines of the Granth, and for each stored verse: its first line, how many lines, theme, English."""
    database = sqlite3.connect(f"file:{source / 'granth' / 'database.sqlite'}?mode=ro", uri=True)
    lines = [
        (ang, re.sub("(Amar|Ram)das", r"\1 Das", writer).replace(" Ji", ""), to_unicode(text), shabad, squeeze(re.sub(r"[;.]|\|\d*\|?", "", latin)))
        for ang, writer, text, shabad, latin in database.execute(
            "select l.source_page, w.name_english, l.gurmukhi, s.id, t.transliteration from lines l "
            "join shabads s on s.id = l.shabad_id join writers w on w.id = s.writer_id "
            "join transliterations t on t.line_id = l.id and t.language_id = 1 where s.source_id = 1 order by l.order_id"
        )
    ]
    assert len(lines) == 60555
    verses = []
    for entry in _entries("granth_verses.txt"):
        ang, count, opening, theme, english = entry
        words = _letters(opening)
        first = max(
            (i for i, line in enumerate(lines) if line[0] == int(ang)),
            key=lambda i: (len(words & _letters(lines[i][2])), -len(_letters(lines[i][2]))),
        )
        found = len(words & _letters(lines[first][2])) / len(words)
        assert found >= 0.8, f"Ang {ang}: {opening} not found, closest is {lines[first][2]}"
        verses.append((first, int(count), ang, theme, english))
    return lines, verses


def granth(source: Path):
    lines, verses = _granth(source)
    return [
        (ang, " / ".join(line[2] for line in lines[first:first + count]), english, theme, lines[first][1])
        for first, count, ang, theme, english in verses
    ]


def granth_latin(source: Path):
    lines, verses = _granth(source)
    return [
        (str(number), " / ".join(line[4] for line in lines[first:first + count]))
        for number, (first, count, *_) in enumerate(verses, start=1)
    ]


def granth_around(source: Path):
    """The lines before and after each verse, from the same hymn: Gurmukhi and Latin letters."""
    lines, verses = _granth(source)
    rows = []
    for number, (first, count, *_) in enumerate(verses, start=1):
        for place, some in (("before", lines[max(0, first - 6):first]), ("after", lines[first + count:first + count + 6])):
            same = [line for line in some if line[3] == lines[first][3]]
            if same:
                rows.append((f"{number} {place}", " / ".join(line[2] for line in same), " / ".join(line[4] for line in same)))
    return rows


def gita_latin(source: Path):
    return [
        (f'{verse["chapter_number"]}:{verse["verse_number"]}', " / ".join(filter(None, map(squeeze, verse["transliteration"].splitlines()))))
        for verse in json.loads((source / "gita" / "verse.json").read_text("utf-8"))
    ]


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


def _entries(name: str) -> list[list[str]]:
    lines = (TOOLS / name).read_text("utf-8").splitlines()
    return [[part.strip() for part in line.split("|")] for line in lines if line and not line.startswith("#")]


def _words(text: str) -> list[str]:
    return re.findall("[a-z]+", re.sub(r"-\s*\n\s*", "", text).lower().replace("’", "").replace("'", ""))


def jain(source: Path):
    """The hand-corrected verses, each compared with the scan it was read from."""
    works = {
        "Uttaradhyayana": ("jain_ia/sbe45.txt", "Hermann Jacobi, 1895", "https://archive.org/details/gainastras02jaco"),
        "Sutrakritanga": ("jain_ia/sbe45.txt", "Hermann Jacobi, 1895", "https://archive.org/details/gainastras02jaco"),
        "Acharanga": ("jain_ia/sbe22.txt", "Hermann Jacobi, 1884", "https://archive.org/details/gainastras01aco"),
        "Tattvartha": ("jain_tatt/tatt1.txt", "J. L. Jaini, 1920", "https://archive.org/details/in.ernet.dli.2015.484769"),
    }
    scans = {file: _words((source / file).read_text("utf-8", "replace")) for file, _, _ in works.values()}
    rows = []
    for ref, theme, english in _entries("jain_verses.txt"):
        file, by, url = works[ref.split()[0]]
        scan, words = scans[file], _words(english)
        # Look around every place where one of the rarer words of the verse stands
        rare = sorted(set(words), key=lambda word: scan.count(word) or 10**9)[:3]
        starts = {i - words.index(word) for word in rare for i, other in enumerate(scan) if other == word}
        best = 0
        for start in starts:
            window = scan[max(0, start - 5):start + len(words) + 25]
            same = sum(m.size for m in SequenceMatcher(None, words, window, autojunk=False).get_matching_blocks())
            best = max(best, same / len(words))
        if best < 0.8:
            print(f"  {ref}: only {best:.0%} of the words are in the scan")
        assert best >= 0.6, ref
        rows.append((ref, "", english, theme, "", by, url))
    return rows


PUBLIC_PAGES = {
    "universe": ("NASA", "NASA Science, Universe", "https://science.nasa.gov/universe/overview/"),
    "bigbang": ("NASA", "NASA Science, The Big Bang", "https://science.nasa.gov/universe/the-big-bang/"),
    "climate": ("NASA", "NASA Science, Evidence", "https://science.nasa.gov/climate-change/evidence/"),
    "earthage": ("USGS", "US Geological Survey, Age of the Earth", "https://pubs.usgs.gov/gip/geotime/age.html"),
    "genetics": ("NHGRI", "National Human Genome Research Institute", "https://www.genome.gov/about-genomics/fact-sheets/Genetics-vs-Genomics"),
    "race": ("NHGRI", "National Human Genome Research Institute", "https://www.genome.gov/genetics-glossary/Race"),
    "addiction": ("NIDA", "National Institute on Drug Abuse", "https://nida.nih.gov/publications/drugs-brains-behavior-science-addiction/drug-misuse-addiction"),
    "meditation": ("NCCIH", "National Center for Complementary and Integrative Health", "https://www.nccih.nih.gov/health/meditation-and-mindfulness-effectiveness-and-safety"),
    "stress": ("NIMH", "National Institute of Mental Health", "https://www.nimh.nih.gov/health/publications/so-stressed-out-fact-sheet"),
    "depression": ("NIMH", "National Institute of Mental Health", "https://www.nimh.nih.gov/health/topics/depression"),
}


def _plain(page: str) -> str:
    """The text of a web page or of a summary, without its tags."""
    return squeeze(html.unescape(re.sub(r"</?[a-zA-Z][^>]*>", " ", re.sub(r"(?is)<(script|style)\b.*?</\1>|<sup.*?</sup>", "", page))))


def _abstract(source: Path, paper: str) -> str:
    text = json.loads((source / "science" / f"{paper}.json").read_text("utf-8"))["abstractText"]
    return " / ".join(filter(None, (_plain(part) for part in re.split(r"(?=<h4>)", text.replace("</h4>", ": ")))))


def science(source: Path):
    rows = []
    for key, theme, sentence in _entries("science_quotes.txt"):
        if key in PUBLIC_PAGES:
            ref, by, url = PUBLIC_PAGES[key]
            text = _plain((source / "usgov" / f"{key}.html").read_text("utf-8", "replace"))
        else:
            paper = json.loads((source / "science" / f"{key}.json").read_text("utf-8"))
            assert paper["license"] == "cc by", key
            authors = [author.strip() for author in paper["authorString"].rstrip(".").split(",")]
            first = re.sub(r"\s[A-Z-]+$", "", authors[0])
            ref = f"{first}{' et al.' if len(authors) > 1 else ''}, {paper['pubYear']}"
            by = paper["journalInfo"]["journal"]["title"].split(" : ")[0]
            url = f"https://pubmed.ncbi.nlm.nih.gov/{key}/"
            text = _abstract(source, key)
        assert re.sub(r"\W", "", sentence) in re.sub(r"\W", "", text), f"{key}: this sentence is not in the source: {sentence}"
        rows.append((ref, "", sentence, theme, "", by, url))
    return rows


# ── Translations into Indian languages, all by people ────────────────────────

QURAN_TRANSLATIONS = {
    "hi": "hindi_omari", "ur": "urdu_junagarhi", "bn": "bengali_rwwad", "te": "telugu_muhammad", "ta": "tamil_omar",
    "gu": "gujarati_omari", "kn": "kannada_hamza", "ml": "malayalam_kunhi", "pa": "punjabi_arif", "as": "assamese_rafeeq",
}
BIBLE_TRANSLATIONS = {
    "hi": "hin2017", "ur": "urdoucv", "bn": "benirv", "te": "tel2017", "ta": "tam2017", "gu": "guj2017",
    "kn": "kanirv", "ml": "mal", "pa": "pan", "as": "asmfb", "mr": "mar", "or": "ory",
}


def quran_translation(source: Path, language: str):
    key = QURAN_TRANSLATIONS[language]
    with tempfile.TemporaryDirectory() as folder:
        zipfile.ZipFile(source / "quranenc" / f"{key}.zip").extract(f"{key}.sqlite", folder)
        database = sqlite3.connect(Path(folder) / f"{key}.sqlite")
        found = database.execute("select sura, aya, translation, footnotes from translations order by sura, aya").fetchall()
        database.close()
    assert len(found) == 6236
    # The publisher allows no changes, so only the line breaks are written differently
    return [(f"{sura}:{aya}", *(" / ".join(filter(None, map(squeeze, (t or "").splitlines()))) for t in texts)) for sura, aya, *texts in found]


def bible_translation(source: Path, language: str):
    name = BIBLE_TRANSLATIONS[language]
    rows = []
    for (book, chapter, verse), text in _verse_per_line(source / "irv" / f"{name}_vpl.zip", f"{name}_vpl.txt").items():
        text = re.sub(r"\s*\([^()]*\d+:\d+[^()]*\)", "", text)  # references to other verses
        rows.append((f"{BIBLE_BOOKS[book]} {chapter}:{verse}", squeeze(re.sub("[\xad\x90\u200e\u200f]", "", text)), ""))
    assert len(rows) > 31000
    return rows


def _pages(file: Path) -> str:
    pages = json.loads(file.read_text("utf-8"))
    return "\n".join(re.sub(r"(?s)<noinclude>.*?</noinclude>|<!--.*?-->|<ref.*?</ref>", "", pages[key]) for key in sorted(pages, key=int))


def _unwiki(text: str) -> str:
    return squeeze(re.sub(r"<[^>]*>|\{\{[^{}]*\}\}|\'{2,}|\[\[[^\]]*\]\]", "", text))


# In most printed Gitas chapter 13 has 34 verses. The stored text also has the question of Arjuna before them.
GITA_LENGTHS = [47, 72, 43, 42, 29, 47, 30, 28, 34, 42, 55, 20, 34, 27, 20, 24, 28, 78]


def _place(numbers: list[int]) -> list[str]:
    """
    The Gita reference of each number in a text that only prints verse numbers, or "" where a number is
    something else: the longest series that runs through the 18 chapters without going back.
    """
    starts = [sum(GITA_LENGTHS[:i]) for i in range(18)]
    best = []  # for each number and chapter: (length, position, place before it)
    ends = [(0, None)] * (sum(GITA_LENGTHS) + 1)  # best series that ends at or before each verse
    for i, number in enumerate(numbers):
        found = []
        for chapter, length in enumerate(GITA_LENGTHS):
            if 1 <= number <= length:
                place = starts[chapter] + number
                count, before = ends[place - 1]
                found.append((count + 1, place, len(best), before))
                best.append((i, chapter, number, before))
        for count, place, index, _ in found:
            for later in range(place, len(ends)):
                if ends[later][0] >= count:
                    break
                ends[later] = (count, index)
    places, index = [""] * len(numbers), ends[-1][1]
    while index is not None:
        i, chapter, number, index = best[index]
        places[i] = f"{chapter + 1}:{number + (chapter == 12)}"
    return places


def gita_gujarati(source: Path):
    """Gandhi's Anasakti Yog. A few verses are printed together or without a clear number: those are left out."""
    text = _pages(source / "gandhi_gu" / "pages.json").translate(str.maketrans("૦૧૨૩૪૫૬૭૮૯", "0123456789"))
    text = re.sub(r"\{\{float right\|\s*([\d\s–-]+)\.?\s*\}\}", r" \1.", text)
    found = []
    for paragraph in re.split(r"\n\s*\n", text):
        match = re.fullmatch(r"(.*?)\s(\d+)(?:\s*[–-]\s*(\d+))?\s*\.", _unwiki(paragraph))
        if match and "નોંધ" not in paragraph:
            found.append((match[1].strip(), int(match[3] or match[2]), bool(match[3])))
    rows = []
    for (words, _, several), ref in zip(found, _place([number for _, number, _ in found])):
        if ref and not several and len(words) > 24 and not re.search(r"[\d{}|=]", words):
            rows.append((ref, words, ""))
    assert len(rows) > 550 and len({ref for ref, _, _ in rows}) == len(rows)
    return rows


def gita_tamil(source: Path):
    pages = json.loads((source / "bharati_ta" / "pages.json").read_text("utf-8"))
    titles = ("முதல் இரண்டாம் மூன்றாம் நான்காம் ஐந்தாம் ஆறாம் ஏழாம் எட்டாம் ஒன்பதாம் பத்தாம் பதினொன்றாம் பனிரெண்டாம் "
              "பதின்மூன்றாம் பதினான்காம் பதினைந்தாம் பதினாறாம் பதினேழாம் பதினெட்டாம்").split()
    rows = []
    for chapter, title in enumerate(titles, start=1):
        # Each verse starts on a new line with its number; who speaks stands on a line of its own
        found = re.findall(r"(?m)^\W*(\d+)\s*[.,]\s*(.+(?:\n(?!\W*\d+\s*[.,]|\s*$).+)*)", pages[f"{title} அத்தியாயம்"])
        assert [int(number) for number, _ in found] == list(range(1, len(found) + 1)), chapter
        rows += [(f"{chapter}:{number}", _unwiki(text), "") for number, text in found]
    assert len(rows) == 701
    return rows


# ── Commentaries ─────────────────────────────────────────────────────────────

def _paragraphs(text: str) -> str:
    return " / ".join(filter(None, (_plain(part) for part in re.split(r"</p>|\n", text))))


def quran_notes(source: Path):
    """Maulana Wahiduddin Khan explains several verses at once. The note stands at the last of them."""
    return [(ref, _paragraphs(text)) for ref, text in json.loads((source / "tazkirul" / "en.json").read_text("utf-8"))]


def bible_notes(source: Path):
    rows = []
    for book in json.loads((source / "tyndale" / "complete.json").read_text("utf-8"))["books"]:
        for chapter in book["chapters"]:
            for item in chapter["chapter"]["content"]:
                if item.get("type") == "verse" and book["id"] in TYNDALE_BOOKS:
                    text = " / ".join(_plain(part) for part in item["content"] if isinstance(part, str))
                    rows.append((f"{TYNDALE_BOOKS[book['id']]} {chapter['chapter']['number']}:{item['number']}", text))
    assert len({row[0].rsplit(" ", 1)[0] for row in rows}) == 66
    return rows


TYNDALE_BOOKS = dict(zip(
    "GEN EXO LEV NUM DEU JOS JDG RUT 1SA 2SA 1KI 2KI 1CH 2CH EZR NEH EST JOB PSA PRO ECC SNG ISA JER LAM EZK DAN "
    "HOS JOL AMO OBA JON MIC NAM HAB ZEP HAG ZEC MAL MAT MRK LUK JHN ACT ROM 1CO 2CO GAL EPH PHP COL 1TH 2TH 1TI "
    "2TI TIT PHM HEB JAS 1PE 2PE 1JN 2JN 3JN JUD REV".split(), BIBLE_BOOKS.values(),
))


def torah_notes(source: Path):
    rows = []
    for chapter, licence, verses in json.loads((source / "rashi" / "en.json").read_text("utf-8")):
        assert licence == "CC-BY"
        for number, comments in enumerate(verses, start=1):
            if comments:
                rows.append((f"{chapter}:{number}", " / ".join(_plain(re.sub(r"<i [^>]*></i>", "", c)) for c in comments)))
    return rows


def gita_notes(source: Path):
    """
    The beginning of Shankara's comment on a verse. The scan is full of misread words, so a sentence
    is only used if all its words are known, and nothing after the first unknown one.
    """
    text = re.sub(r"[ \t]+", " ", (source / "gita_comm" / "sastri1901.txt").read_text("utf-8", "replace"))
    known = {word for name in ("christianity", "judaism", "hinduism", "jainism") for word in _words(
        gzip.decompress((OUTPUT / f"{name}.tsv.gz").read_bytes()).decode("utf-8").replace("\u0000", ""))}
    counts = {}
    for word in _words(text):
        counts[word] = counts.get(word, 0) + 1
    known |= {word for word, count in counts.items() if count >= 12 and len(word) > 2}
    headings = [(m.start(), m.end(), int(m[1])) for m in re.finditer(r"(?m)^ ?(\d{1,2})[.,] (?=[A-Z])", text)]
    rows = {}
    refs = _place([number for _, _, number in headings])
    for (_, start, _), ref, following in zip(headings, refs, [h[0] for h in headings[1:]] + [len(text)]):
        if not ref:
            continue
        paragraphs = [squeeze(re.sub(r"-\s*\n\s*", "", p)) for p in re.split(r"\n\s*\n", text[start:following])]
        comment = ""
        for sentence in re.split(r"(?<=[.?!])\s+(?=[A-Z])", paragraphs[1] if len(paragraphs) > 1 else ""):
            clean = re.fullmatch(r"[A-Z][A-Za-z ,.;:?!'’()—-]+[.?!]", sentence) and all(word in known for word in _words(sentence))
            if not clean or len(comment) + len(sentence) > 800:
                break
            comment = f"{comment} {re.sub(r' (?=[;:,.?!])', '', sentence)}".strip()
        if len(comment) > 90:
            rows[ref] = comment
    # A few comments are still spoiled by misread words
    return [(ref, text) for ref, text in rows.items() if ref not in ("2:37", "6:26", "9:2", "11:52", "18:10", "17:20", "3:35")]


def science_notes(source: Path):
    """The whole summary of each paper, so that a sentence can be read where it stands."""
    return [
        (str(number), _abstract(source, key)) for number, (key, _, _) in enumerate(_entries("science_quotes.txt"), start=1)
        if key not in PUBLIC_PAGES
    ]


def save(name: str, rows) -> None:
    assert rows and all("\t" not in field and "\n" not in field for row in rows for field in row)
    text = "".join("\t".join(row) + "\n" for row in rows)
    file = OUTPUT / f"{name}.tsv.gz"
    file.write_bytes(gzip.compress(text.encode("utf-8"), mtime=0))  # mtime=0: same input, same file
    print(f"{name:20} {len(rows):6} verses {len(text.encode('utf-8')) // 1024:6} KB, compressed {file.stat().st_size // 1024} KB", flush=True)


if __name__ == "__main__":
    downloads = Path(sys.argv[1])
    OUTPUT.mkdir(exist_ok=True)
    texts = {
        "islam": quran, "hinduism": gita, "christianity": bible, "buddhism": dhammapada,
        "judaism": tanakh, "sikhism": granth, "zoroastrianism": gathas, "jainism": jain, "science": science,
        "islam.latin": lambda source: [(row[0], arabic(row[1])) for row in quran(source)],
        "judaism.latin": lambda source: [(row[0], hebrew(row[1])) for row in tanakh(source)],
        "hinduism.latin": gita_latin, "sikhism.latin": granth_latin, "sikhism.around": granth_around,
        "hinduism.gu": gita_gujarati, "hinduism.ta": gita_tamil,
        "islam.notes": quran_notes, "christianity.notes": bible_notes, "judaism.notes": torah_notes,
        "hinduism.notes": gita_notes, "science.notes": science_notes,
        **{f"islam.{code}": (lambda source, code=code: quran_translation(source, code)) for code in QURAN_TRANSLATIONS},
        **{f"christianity.{code}": (lambda source, code=code: bible_translation(source, code)) for code in BIBLE_TRANSLATIONS},
    }
    for name in sys.argv[2:] or texts:
        save(name, texts[name](downloads))
