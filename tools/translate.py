"""
Translates the page with Gemini: the texts of src/app/i18n/en.json, and the daily verses.

Run:  python tools/translate.py [hi ta ...]

It only fills in what is missing. After changing an English text, delete that text from the
other files and run this again. Someone who speaks the language should read the result.
"""

import asyncio
import json
import re
import sys
from pathlib import Path

import httpx

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "padho-backend-python"))

from gemini_proxy import API_KEYS, SAFETY_SETTINGS  # noqa: E402
from prompts import LANGUAGES  # noqa: E402
from scriptures import find  # noqa: E402

TEXTS = ROOT / "src" / "app" / "i18n"
DAILY = ROOT / "src" / "app" / "daily"

# Too slow for answering questions, but much better than the fast models in the smaller languages.
# Google allows 20 free requests a day for each. The second one takes over when the first is used up or busy.
MODELS = ["gemini-4-helium", "gemini-4-hydrogen"]
AT_ONCE = 4

CODES = {
    "hi": "Hindi", "bn": "Bengali", "te": "Telugu", "mr": "Marathi", "ta": "Tamil", "gu": "Gujarati",
    "kn": "Kannada", "ml": "Malayalam", "pa": "Punjabi", "or": "Odia", "as": "Assamese", "ur": "Urdu",
}

# Short verses that can be understood on their own. The page shows another tradition every day.
VERSES = {
    "hinduism": ["2:47", "2:14", "2:70", "4:38", "6:5", "6:32", "9:26", "12:13-14"],
    "islam": ["94:5-6", "49:13", "39:53", "13:28", "41:34", "3:134", "2:153", "93:3-5"],
    "christianity": ["Matthew 5:9", "Matthew 7:12", "Matthew 11:28", "John 13:34", "1 Corinthians 13:4-7",
                     "Philippians 4:6-7", "Romans 12:21", "Galatians 5:22-23"],
    "buddhism": ["5", "50", "103", "122", "183", "197", "223", "354"],
    "judaism": ["Psalms 23:1", "Psalms 34:15", "Micah 6:8", "Isaiah 2:4", "Isaiah 40:31", "Leviticus 19:18",
                "Ecclesiastes 3:1", "Proverbs 15:1"],
    "sikhism": ["1", "17", "20", "21", "52", "62", "90", "91"],  # lines of tools/granth_verses.txt
    "zoroastrianism": ["30:2", "34:15", "43:3", "44:3", "44:4", "44:5", "48:7", "51:21"],
}

PAGE_PROMPT = """You translate the texts of an app into {language} ({native}). In the app, people in India ask \
questions about life, and eight faiths and science answer with verses from their scriptures.

Write {language} the way people really speak and read it today: easy words, short, warm, with the polite form \
of "you". Use the usual {language} names of the religions and scriptures. Buttons and headings stay as short as \
in English. Keep {{name}}, {{ref}} and {{verse}} exactly as they are: other words are put in their place \
unchanged, so build the sentence so that no ending has to be attached to them. Keep the numbers 14416 and 112 \
in these digits, and write AI the way it is usually written in {language}.

What some of the keys mean:
names.all: the button that lets all nine answer together
sources: books as the most widely used {language} Bible calls them, and authors in the Guru Granth Sahib
exact, exactBy, exactAi: the line under a verse that says its words are the original ones, and who translated it
shared, differ: headings for what the traditions have in common, and where they differ
challenge: a button that asks for the arguments against an answer; challenged: the heading above them
dark, light: buttons for dark or light colors of the page
unsaved: the answer was removed from the saved ones
questions: examples a person can tap to ask
care...: for a person who may be thinking of suicide. Calm, kind and plain, with the usual word for suicide.

Reply with JSON: the same keys, each with its {language} text."""

VERSES_PROMPT = """You translate scripture into {language} ({native}). For most verses you get the original and an \
English translation, for some only the English. Translate from the original where there is one, and use the \
English only to understand it. Translate closely, sentence by sentence, without adding, explaining or leaving \
out anything. Write dignified {language} that people today understand, and use the names and words that \
followers of that religion use in {language} for God and for sacred things. Write the LORD of the Hebrew Bible \
as the {language} word for Lord, never as a form of Jehovah: Jews do not speak that name. Do not repeat the original.

Reply with JSON: the same keys, each with its {language} translation."""


def flatten(value, key="") -> dict[str, str]:
    """{"names": {"all": "x"}} becomes {"names.all": "x"}."""
    if isinstance(value, str):
        return {key: value}
    items = value.items() if isinstance(value, dict) else enumerate(value)
    return {k: v for name, part in items for k, v in flatten(part, f"{key}.{name}" if key else str(name)).items()}


def rebuild(pattern, flat: dict[str, str], key=""):
    """The opposite of flatten, in the shape and order of the pattern."""
    if isinstance(pattern, str):
        return flat[key]
    path = lambda name: f"{key}.{name}" if key else str(name)  # noqa: E731
    if isinstance(pattern, dict):
        return {name: rebuild(part, flat, path(name)) for name, part in pattern.items()}
    return [rebuild(part, flat, path(i)) for i, part in enumerate(pattern)]


def fits(english: str, translation) -> bool:
    """Whether the placeholders and phone numbers of the English text are all there."""
    marks = lambda text: sorted(re.findall(r"\{\w+\}|\d{3,}", text))  # noqa: E731
    return isinstance(translation, str) and bool(translation.strip()) and marks(translation) == marks(english)


async def ask(client: httpx.AsyncClient, prompt: str, texts: dict) -> dict:
    body = {
        "systemInstruction": {"parts": [{"text": prompt}]},
        "contents": [{"role": "user", "parts": [{"text": json.dumps(texts, ensure_ascii=False)}]}],
        "generationConfig": {"responseMimeType": "application/json", "maxOutputTokens": 60000},
        "safetySettings": SAFETY_SETTINGS,
        "store": False,
    }
    for pause in (25, 25, 25, 0):
        for model in MODELS:
            response = await client.post(
                f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                headers={"x-goog-api-key": API_KEYS[0]}, json=body,
            )
            if response.status_code == 200:
                parts = response.json()["candidates"][0]["content"]["parts"]
                return json.loads("".join(part.get("text", "") for part in parts if not part.get("thought")))
        await asyncio.sleep(pause)
    raise RuntimeError(f"{response.status_code}: {response.json()['error']['message'][:120]}")


async def fill(client, limit, file: Path, prompt: str, code: str, english: dict, sources: dict, pattern=None):
    """Adds the missing translations to a file."""
    done = flatten(json.loads(file.read_text("utf-8"))) if file.exists() else {}
    done = {key: text for key, text in done.items() if key in english}
    missing = [key for key in english if key not in done]
    if missing:
        language = CODES[code]
        async with limit:
            try:
                found = await ask(client, prompt.format(language=language, native=LANGUAGES[language]),
                                  {key: sources[key] for key in missing})
            except Exception as error:  # the other languages can still work
                print(f"{file.parent.name}/{file.name}: {type(error).__name__} {error}")
                return
        done |= {key: found[key].strip() for key in missing if fits(english[key], found.get(key))}

    still = [key for key in english if key not in done]
    print(f"{file.parent.name}/{file.name}: {len(done)} texts" + (f", still missing: {still}" if still else ""))
    if pattern and still:
        done |= {key: english[key] for key in still}  # the page needs every text
    result = rebuild(pattern, done) if pattern else {key: done[key] for key in english if key in done}
    file.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", "utf-8", newline="\n")


async def main(codes: list[str]):
    passages = [find(id, ref) for id, refs in VERSES.items() for ref in refs]
    (DAILY / "verses.json").write_text(json.dumps(passages, ensure_ascii=False, indent=2) + "\n", "utf-8", newline="\n")
    verses = {f"{p['id']} {p['ref']}": p for p in passages}

    page = json.loads((TEXTS / "en.json").read_text("utf-8"))
    texts = flatten(page)
    limit = asyncio.Semaphore(AT_ONCE)
    async with httpx.AsyncClient(timeout=280) as client:
        await asyncio.gather(*[job for code in codes for job in (
            fill(client, limit, TEXTS / f"{code}.json", PAGE_PROMPT, code, texts, texts, page),
            fill(client, limit, DAILY / f"{code}.json", VERSES_PROMPT, code,
                 {key: p["english"] for key, p in verses.items()},
                 {key: {"original": p["original"], "english": p["english"]} for key, p in verses.items()}),
        )])


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1:] or list(CODES)))
