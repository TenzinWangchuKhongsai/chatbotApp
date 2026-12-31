"""
The texts stored with the app. The AI only names a verse; its words are looked up here,
so a quote can't be misremembered. tools/build_scriptures.py makes the files:

    <book>.tsv.gz              reference, original, English, theme, author (, who wrote it, link)
    <book>.<language>.tsv.gz   reference, translation, footnotes. All translated by people.
    <book>.latin.tsv.gz        reference, the original in Latin letters
    <book>.notes.tsv.gz        reference, commentary
    sikhism.around.tsv.gz      the lines of the hymn before and after a verse
"""

import gzip
import re
from bisect import bisect_left
from functools import cache, lru_cache
from pathlib import Path
from typing import NamedTuple
from urllib.parse import quote

FOLDER = Path(__file__).parent / "scriptures"

MAX_VERSES = 4
ENOUGH_TEXT = 600  # characters of English after which a passage gets no further verse
AROUND = 3         # verses shown before and after a passage


class Book(NamedTuple):
    lang: str        # language of the original
    translator: str  # of the English text. Empty: an AI translated it, and the page says so
    url: str         # where a reader can check the verse


BOOKS = {
    "islam": Book("ar", "Marmaduke Pickthall", "https://quran.com/{chapter}/{verses}"),
    "hinduism": Book("sa", "Shri Purohit Swami", "https://heritage.iitk.ac.in/SBG/{chapter}.{first}"),
    "christianity": Book("", "World English Bible", "https://www.biblegateway.com/passage/?search={ref}&version=WEB"),
    "buddhism": Book("pi", "Bhikkhu Sujato", "https://suttacentral.net/dhp{first}/en/sujato"),
    "judaism": Book("he", "Jewish Publication Society, 1917", "https://www.sefaria.org/{book}.{chapter}.{verses}"),
    "sikhism": Book("pa", "", "https://www.sikhitothemax.org/ang?ang={ref}&source=G"),
    "zoroastrianism": Book("", "C. Bartholomae", "https://www.avesta.org/yasna/yasna.htm#y{chapter}"),
    # Verses and sentences from many books and papers. Each names its own translator or journal, and link.
    "jainism": Book("", "", ""),
    "science": Book("", "", ""),
}

# In these books the AI picks a number from a list. The numbers follow the order of the file.
NUMBERED = ("sikhism", "jainism", "science")

QURANENC, BIBLE = "{}, QuranEnc.com {}", "Indian Revised Version, Bridge Connectivity Solutions"
# Translations by people, by the language names in prompts.py: code of the file, and who made it
TRANSLATIONS = {
    "islam": {
        "Hindi": ("hi", QURANENC.format("Azizul Haq Al-Omari", "1.1.5")),
        "Urdu": ("ur", QURANENC.format("Muhammad Ibrahim Junagarhi", "1.1.3")),
        "Bengali": ("bn", QURANENC.format("Rowwad Translation Center", "1.1.4")),
        "Telugu": ("te", QURANENC.format("Abdurrahim ibn Muhammad", "1.0.9")),
        "Tamil": ("ta", QURANENC.format("Omar Sharif ibn Abdussalam", "1.0.4")),
        "Gujarati": ("gu", QURANENC.format("Rabella Al-Omari", "1.1.4")),
        "Kannada": ("kn", QURANENC.format("Muhammad Hamza Batur", "1.0.3")),
        "Malayalam": ("ml", QURANENC.format("Abdul Hamid Haidar Al-Madani, Kunhi Muhammad", "1.0.3")),
        "Punjabi": ("pa", QURANENC.format("Arif Haleem", "1.0.1")),
        "Assamese": ("as", QURANENC.format("Rafiqul Islam Habibur-Rahman", "1.0.5")),
    },
    "christianity": {
        "Hindi": ("hi", BIBLE), "Bengali": ("bn", BIBLE), "Telugu": ("te", BIBLE), "Tamil": ("ta", BIBLE),
        "Gujarati": ("gu", BIBLE), "Kannada": ("kn", BIBLE), "Punjabi": ("pa", BIBLE), "Assamese": ("as", BIBLE),
        "Marathi": ("mr", BIBLE), "Odia": ("or", BIBLE),
        "Malayalam": ("ml", "Indian Revised Version, Bridge Communication Systems"),
        "Urdu": ("ur", "Urdu Contemporary Version, Biblica"),
    },
    "hinduism": {"Gujarati": ("gu", "M. K. Gandhi"), "Tamil": ("ta", "Subramania Bharati")},
}

LATIN = ("islam", "hinduism", "judaism", "sikhism")

# Who explains the verses
NOTES = {
    "islam": ("Maulana Wahiduddin Khan, Tazkirul Quran", "https://quran.com/{key}/tafsirs/tazkirul-quran-en"),
    "hinduism": ("Shankara, translated by A. Mahadeva Sastri", "https://archive.org/details/bhagavadgitawith00maharich"),
    "christianity": ("Tyndale Open Study Notes", "https://www.tyndaleopenresources.com"),
    "judaism": ("Rashi, Metsudah Publications", "https://www.sefaria.org/Rashi_on_{key}"),
    "science": ("Summary of the study", ""),
}

# "Matthew 5:9", "2:285-286", "Surah 2:286", "2.47" or, where verses are numbered through, "183"
REFERENCE = re.compile(r"(.*?)\s*(\d{1,3})(?:\s*[:.]\s*(\d{1,3}))?(?:\s*[-–]\s*(\d{1,3}))?")
OTHER_NAMES = {"psalm": "psalms", "song of solomon": "song of songs"}


def _rows(name: str) -> list[list[str]]:
    text = gzip.decompress((FOLDER / f"{name}.tsv.gz").read_bytes()).decode("utf-8")
    return [line.split("\t") for line in text.strip("\n").split("\n")]


@cache
def _verses(perspective: str) -> dict[str, list[str]]:
    """Every verse of a book by its key: the reference in small letters, or its number in the file."""
    rows = _rows(perspective)
    if perspective in NUMBERED:
        return {str(number): row for number, row in enumerate(rows, start=1)}
    return {row[0].lower(): row for row in rows}


@cache
def _places(perspective: str) -> tuple[list[str], dict[str, int]]:
    """The keys of a book in their order, and the place of each."""
    keys = list(_verses(perspective))
    return keys, {key: place for place, key in enumerate(keys)}


@lru_cache(maxsize=8)  # a translation of the Bible takes some 30 MB of memory
def _more(name: str) -> dict[str, list[str]]:
    """What is known about the verses of a book besides their text."""
    return {row[0].lower(): row[1:] for row in _rows(name)}


def themes(perspective: str) -> list[tuple[str, str]]:
    """What the verses are about, for the books the AI does not know by heart."""
    page = "Ang {}: " if perspective == "sikhism" else ""
    return [(ref, page.format(row[0]) + row[3]) for ref, row in _verses(perspective).items() if row[3]]


def _keys(perspective: str, reference: str) -> list[str]:
    """The keys of the verse, or of up to four verses in a row, that a reference names."""
    match = REFERENCE.fullmatch(reference.strip())
    if perspective not in BOOKS or not match:
        return []

    name, chapter, verse, last = match.groups()
    first = int(verse or chapter)
    if perspective in NUMBERED and verse:
        return []
    if perspective == "buddhism" or perspective in NUMBERED:
        prefix = ""
    elif not verse:
        return []
    elif perspective in ("christianity", "judaism"):
        prefix = f"{OTHER_NAMES.get(name.lower(), name.lower())} {int(chapter)}:"
    else:
        prefix = f"{int(chapter)}:"

    keys, length = [], 0
    count = 1 if perspective in NUMBERED else MAX_VERSES
    for number in range(first, max(first, min(int(last or first), first + count - 1)) + 1):
        row = _verses(perspective).get(f"{prefix}{number}")
        if not row or length > ENOUGH_TEXT:
            break
        keys.append(f"{prefix}{number}")
        length += len(row[2])
    return keys


def _translated(perspective: str, keys: list[str], language: str) -> dict:
    """The verses as people translated them, with their footnotes. Empty if one of them is missing."""
    code, translator = TRANSLATIONS.get(perspective, {}).get(language, ("", ""))
    rows = [_more(f"{perspective}.{code}").get(key) for key in keys] if code else []
    if not rows or not all(row and row[0] for row in rows):
        return {}
    footnotes = "\n".join(row[1] for row in rows if len(row) > 1 and row[1])
    return {
        "translation": " ".join(row[0] for row in rows).replace(" / ", "\n"),
        "translator": translator,
        **({"footnotes": footnotes.replace(" / ", "\n")} if footnotes else {}),
    }


def _latin(perspective: str, keys: list[str]) -> str:
    if perspective not in LATIN:
        return ""
    rows = _more(f"{perspective}.latin")
    return "\n".join(rows[key][0] for key in keys if key in rows).replace(" / ", "\n")


def find(perspective: str, reference: str, language: str = "English") -> dict | None:
    """The verse, or up to four verses in a row, that a reference names. None if there is no such verse."""
    keys = _keys(perspective, reference)
    if not keys:
        return None
    rows = [_verses(perspective)[key] for key in keys]
    ref, original, english, _, author, *source = rows[0]
    last = keys[-1].rsplit(":", 1)[-1]
    first = keys[0].rsplit(":", 1)[-1]
    verses = first
    if len(rows) > 1:
        verses = f"{first}-{last}"
        ref = f"{ref}–{last}"
        original = "\n".join(row[1] for row in rows).strip()  # only line breaks where nothing is stored
        english = ("\n" if " / " in english else " ").join(row[2] for row in rows)

    # A speech that began before this passage or goes on after it still gets both quotation marks
    if english.count("“") > english.count("”"):
        english += "”"
    elif english.count("“") < english.count("”"):
        english = "“" + english

    book = BOOKS[perspective]
    by, url = source or (book.translator, book.url)
    if not source:
        name, _, chapter = keys[0].rpartition(":")[0].rpartition(" ")
        if perspective == "judaism" and f"{name} {chapter}" in ("exodus 20", "deuteronomy 5"):
            url = url.removesuffix(".{verses}")  # Sefaria counts the Ten Commandments differently
        url = url.format(
            book=ref.rsplit(" ", 1)[0].replace(" ", "_"), chapter=chapter, first=first, verses=verses,
            ref=quote(ref.replace("–", "-"), safe=""),
        )
    latin = _latin(perspective, keys)
    return {
        "id": perspective,
        "key": keys[0] if len(keys) == 1 else f"{keys[0]}-{last}",
        "ref": f"{ref}, {author}" if author else ref,
        "original": original.replace(" / ", "\n"),
        "lang": book.lang,
        "english": english.replace(" / ", "\n"),
        "by": by,
        "url": url,
        **({"latin": latin} if latin else {}),
        **_translated(perspective, keys, language),
    }


def note(perspective: str, reference: str) -> dict | None:
    """What a commentator, or for science the summary of the study, says about a passage."""
    keys = _keys(perspective, reference)
    if perspective not in NOTES or not keys:
        return None
    notes = _more(f"{perspective}.notes")
    if perspective == "islam":  # explains several verses at once, and stands at the last of them
        order, places = _places("islam")
        ends = _note_ends()
        end = bisect_left(ends, places[keys[-1]])
        keys = [order[ends[end]]] if end < len(ends) and order[ends[end]].split(":")[0] == keys[-1].split(":")[0] else []
    found = [key for key in keys if key in notes]
    if not found:
        return None
    by, url = NOTES[perspective]
    if perspective == "science":
        url = _verses("science")[found[0]][6]
    link = found[0].title().replace(" ", "_") if perspective == "judaism" else found[0]
    return {
        "text": "\n".join(notes[key][0] for key in found).replace(" / ", "\n"),
        "by": by,
        "url": url.format(key=link),
    }


@cache
def _note_ends() -> list[int]:
    """The places in the Quran where a comment stands."""
    places = _places("islam")[1]
    return sorted(places[key] for key in _more("islam.notes"))


def around(perspective: str, reference: str, language: str = "English") -> dict | None:
    """A passage with the verses before and after it from the same chapter, and a commentary."""
    keys = _keys(perspective, reference)
    if not keys:
        return None
    verses = []
    if perspective == "sikhism":  # only the hymn around a verse is stored, without a translation
        hymn = _more("sikhism.around")
        for part in ("before", "", "after"):
            if not part:
                verses.append(_one(perspective, keys[0], language) | {"here": True})
            elif row := hymn.get(f"{keys[0]} {part}"):
                verses.append({
                    "ref": "", "original": row[0].replace(" / ", "\n"), "lang": "pa", "latin": row[1].replace(" / ", "\n"),
                    "english": "", "here": False,
                })
    elif perspective not in NUMBERED:
        order, places = _places(perspective)
        chapter = keys[0].rpartition(":")[0]
        first, last = places[keys[0]], places[keys[-1]]
        for key in order[max(0, first - AROUND):last + AROUND + 1]:
            if key.rpartition(":")[0] == chapter:
                verses.append(_one(perspective, key, language) | {"here": first <= places[key] <= last})
    return {"verses": verses, "note": note(perspective, reference)}


def _one(perspective: str, key: str, language: str) -> dict:
    """One verse as the page with the surrounding verses shows it."""
    row = _verses(perspective)[key]
    latin = _latin(perspective, [key])
    return {
        "ref": row[0], "original": row[1].replace(" / ", "\n"), "lang": BOOKS[perspective].lang,
        "english": row[2].replace(" / ", "\n"),
        **({"latin": latin} if latin else {}),
        **_translated(perspective, [key], language),
    }
