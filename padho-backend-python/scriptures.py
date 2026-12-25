"""
The scripture stored with the app. The AI only names a verse; its words are looked up here,
so a quote can't be misremembered. tools/build_scriptures.py makes the files.
"""

import gzip
import re
from functools import cache
from pathlib import Path
from typing import NamedTuple
from urllib.parse import quote

FOLDER = Path(__file__).parent / "scriptures"

MAX_VERSES = 4
ENOUGH_TEXT = 600  # characters of English after which a passage gets no further verse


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
}

# "Matthew 5:9", "2:285-286", "Surah 2:286", "2.47" or, where verses are numbered through, "183"
REFERENCE = re.compile(r"(.*?)\s*(\d{1,3})(?:\s*[:.]\s*(\d{1,3}))?(?:\s*[-–]\s*(\d{1,3}))?")
OTHER_NAMES = {"psalm": "psalms", "song of solomon": "song of songs"}


@cache
def _verses(perspective: str) -> dict[str, list[str]]:
    """Every verse of a book by its reference. Those of the Granth are numbered 1, 2, 3 and so on."""
    text = gzip.decompress((FOLDER / f"{perspective}.tsv.gz").read_bytes()).decode("utf-8")
    rows = [line.split("\t") for line in text.strip("\n").split("\n")]
    if perspective == "sikhism":
        return {str(number): row for number, row in enumerate(rows, start=1)}
    return {row[0].lower(): row for row in rows}


def themes(perspective: str) -> list[tuple[str, str]]:
    """What the best-known verses are about, for the two books the AI does not know by heart."""
    page = "Ang {}: " if perspective == "sikhism" else ""
    return [(ref, page.format(row[0]) + row[3]) for ref, row in _verses(perspective).items() if row[3]]


def find(perspective: str, reference: str) -> dict | None:
    """The verse, or up to four verses in a row, that a reference names. None if there is no such verse."""
    match = REFERENCE.fullmatch(reference.strip())
    if perspective not in BOOKS or not match:
        return None

    name, chapter, verse, last = match.groups()
    first = int(verse or chapter)
    if perspective in ("buddhism", "sikhism"):
        prefix = ""
    elif not verse:
        return None
    elif perspective in ("christianity", "judaism"):
        prefix = f"{OTHER_NAMES.get(name.lower(), name.lower())} {int(chapter)}:"
    else:
        prefix = f"{int(chapter)}:"

    rows = []
    count = 1 if perspective == "sikhism" else MAX_VERSES
    for number in range(first, max(first, min(int(last or first), first + count - 1)) + 1):
        row = _verses(perspective).get(f"{prefix}{number}")
        if not row or sum(len(row[2]) for row in rows) > ENOUGH_TEXT:
            break
        rows.append(row)
    if not rows:
        return None

    ref, original, english, _, author = rows[0]
    verses = str(first)
    if len(rows) > 1:
        verses = f"{first}-{first + len(rows) - 1}"
        ref = f"{ref}–{first + len(rows) - 1}"
        original = "\n".join(row[1] for row in rows).strip()  # only line breaks where nothing is stored
        english = ("\n" if " / " in english else " ").join(row[2] for row in rows)

    # A speech that began before this passage or goes on after it still gets both quotation marks
    if english.count("“") > english.count("”"):
        english += "”"
    elif english.count("“") < english.count("”"):
        english = "“" + english

    book = BOOKS[perspective]
    url = book.url
    if perspective == "judaism" and prefix in ("exodus 20:", "deuteronomy 5:"):
        url = url.removesuffix(".{verses}")  # Sefaria counts the Ten Commandments differently
    return {
        "id": perspective,
        "ref": f"{ref}, {author}" if author else ref,
        "original": original.replace(" / ", "\n"),
        "lang": book.lang,
        "english": english.replace(" / ", "\n"),
        "by": book.translator,
        "url": url.format(
            book=ref.rsplit(" ", 1)[0].replace(" ", "_"), chapter=int(chapter), first=first, verses=verses,
            ref=quote(ref.replace("–", "-"), safe=""),
        ),
    }
