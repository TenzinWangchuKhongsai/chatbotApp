"""
Translates the page with Gemini: the texts of src/app/i18n/en.json, the daily verses and the answers of the
topic pages (tools/topics). Verses that a person has translated are taken from that translation.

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
TOPICS = ROOT / "tools" / "topics"
TOPIC_FILES = ROOT / "src" / "app" / "topics"

# Too slow for answering questions, but much better than the fast models in the smaller languages.
# Google allows 20 free requests a day for each. The second one takes over when the first is used up or busy.
MODELS = ["gemini-4-helium", "gemini-4-hydrogen"]
AT_ONCE = 4
AT_MOST = 100  # texts in one request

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
    "jainism": ["17", "18", "27", "35", "49", "52", "53", "60"],  # lines of tools/jain_verses.txt
    "science": ["1", "5", "6", "21", "41", "55", "67", "70"],  # lines of tools/science_quotes.txt
}
# Where no person has translated them, the page shows these in English
ONLY_ENGLISH = ("jainism", "science")

PAGE_PROMPT = """You translate the texts of an app into {language} ({native}). In the app, people in India ask \
questions about life, and eight faiths and science answer with verses from their scriptures.

Write {language} the way people really speak and read it today: easy words, short, warm, with the polite form \
of "you". Use the usual {language} names of the religions and scriptures. Buttons and headings stay as short as \
in English. Keep {{name}}, {{ref}} and {{verse}} exactly as they are: other words are put in their place \
unchanged, so build the sentence so that no ending has to be attached to them. Keep the phone numbers \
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
careViolence...: for a person who is being hurt by someone close to them. Calm, kind and plain.
root: the heading above the reason why the traditions differ
versus: a button for comparing two of the nine; around: a button that shows the verses before and after this one
latin: a button that shows how the original sounds, in Latin letters
statusPicture: a button that makes a picture for the WhatsApp status. Use the word WhatsApp uses in {language}.
statusMore: stands before the address of the website
savedAnswers: the place where a person keeps answers, verses and own thoughts

Reply with JSON: the same keys, each with its {language} text."""

TOPICS_PROMPT = """You translate short answers to questions of life into {language} ({native}). Eight faiths and \
science answer side by side. People in India read them who may be sad, angry or in debt.

Write {language} the way people really speak and read it today: easy words, short sentences, warm, with the \
polite form of "you". Use the names and words that the followers of each religion use in {language} for God, \
for their holy people and their teachings. Say exactly what the English says: add nothing, leave nothing out, \
and soften nothing. Never turn a description into a quote from scripture. Keep the phone numbers in these digits.

"headline" is what this tradition says, in one short sentence. "root" is the reason why they differ.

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
    # An English text stands where an earlier run found no translation
    done = {key: text for key, text in done.items() if key in english and (text != english[key] or text == "{ref}")}
    missing = [key for key in english if key not in done]
    language = CODES[code]

    async def part(keys: list[str]) -> dict:
        async with limit:
            try:
                found = await ask(client, prompt.format(language=language, native=LANGUAGES[language]),
                                  {key: sources[key] for key in keys})
            except Exception as error:  # the other parts can still work
                print(f"{file.parent.name}/{file.name}: {type(error).__name__} {error}")
                return {}
        return {key: found[key].strip() for key in keys if fits(english[key], found.get(key))}

    for found in await asyncio.gather(*[part(missing[i:i + AT_MOST]) for i in range(0, len(missing), AT_MOST)]):
        done |= found

    still = [key for key in english if key not in done]
    print(f"{file.parent.name}/{file.name}: {len(done)} texts" + (f", {len(still)} still missing, run it again: {still[:3]}" if still else ""))
    if pattern and still:
        done |= {key: english[key] for key in still}  # the page needs every text
    result = rebuild(pattern, done) if pattern else {key: done[key] for key in english if key in done}
    file.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", "utf-8", newline="\n")


def human(passage: dict | None):
    """The translation by a person, with the name of that person. Nothing if there is none."""
    fields = {key: passage[key] for key in ("translation", "translator", "footnotes") if passage.get(key)}
    return fields if "translator" in fields else None


def write(file: Path, content):
    file.write_text(json.dumps(content, ensure_ascii=False, indent=2) + "\n", "utf-8", newline="\n")


async def daily(client, limit, code: str, verses: dict[str, dict]):
    """The daily verses in one language: as people translated them, and the rest by Gemini."""
    file = DAILY / f"{code}.json"
    done = json.loads(file.read_text("utf-8")) if file.exists() else {}
    people = {key: found for key, p in verses.items() if (found := human(find(p["id"], p["key"], CODES[code])))}
    rest = {key: p for key, p in verses.items() if key not in people and p["id"] not in ONLY_ENGLISH}
    write(file, {key: done[key] for key in rest if isinstance(done.get(key), str)})
    await fill(client, limit, file, VERSES_PROMPT, code, {key: p["english"] for key, p in rest.items()},
               {key: {"original": p["original"], "english": p["english"]} for key, p in rest.items()})
    done = json.loads(file.read_text("utf-8")) | people
    write(file, {key: done[key] for key in verses if key in done})


async def topics(client, limit, code: str, english: dict):
    """The answers of the topic pages. Who speaks the language can correct them in tools/topics, and run this again."""
    words = json.loads(json.dumps(english))
    for topic in words.values():
        for answer in topic["answers"]:
            for row in answer["traditions"].values():
                del row["verse"]
    file, texts = TOPICS / f"{code}.json", flatten(words)
    await fill(client, limit, file, TOPICS_PROMPT, code, texts, texts, words)
    write_topics(code, english, json.loads(file.read_text("utf-8")))


def write_topics(code: str, english: dict, translated: dict):
    """Puts texts and verses together, in the form in which the page keeps answers (src/app/chat/answer.ts)."""
    result = {}
    for name, topic in english.items():
        answers = []
        for source, answer in zip(topic["answers"], translated[name]["answers"]):
            lines = [f"@@{part}\n{answer[part]}" for part in ("shared", "differ", "root")]
            passages = []
            for tradition, row in answer["traditions"].items():
                lines.append(f"@@{tradition}\n{row['headline']}\n{row['text']}")
                passages.append(find(tradition, source["traditions"][tradition]["verse"], CODES.get(code, "English")))
            answers.append({"question": answer["question"], "perspective": "all", "language": code,
                            "text": "\n".join(lines), "passages": passages})
        result[name] = {"answers": answers, "more": translated[name]["more"]}
    TOPIC_FILES.mkdir(exist_ok=True)
    (TOPIC_FILES / f"{code}.json").write_text(json.dumps(result, ensure_ascii=False, separators=(",", ":")) + "\n", "utf-8", newline="\n")


async def main(codes: list[str]):
    passages = [find(id, ref) for id, refs in VERSES.items() for ref in refs]
    write(DAILY / "verses.json", passages)
    verses = {f"{p['id']} {p['ref']}": p for p in passages}

    page = json.loads((TEXTS / "en.json").read_text("utf-8"))
    texts = flatten(page)
    questions = json.loads((TOPICS / "en.json").read_text("utf-8"))
    write_topics("en", questions, questions)
    limit = asyncio.Semaphore(AT_ONCE)
    async with httpx.AsyncClient(timeout=280) as client:
        await asyncio.gather(*[job for code in codes for job in (
            fill(client, limit, TEXTS / f"{code}.json", PAGE_PROMPT, code, texts, texts, page),
            daily(client, limit, code, verses),
            topics(client, limit, code, questions),
        )])


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1:] or list(CODES)))
