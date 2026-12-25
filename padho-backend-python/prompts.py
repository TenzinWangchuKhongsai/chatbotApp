"""
The perspectives and languages the app supports, and the instructions sent to Gemini.

A question takes two requests: in the first, Gemini names verses that fit. scriptures.py looks up
their words, and in the second request Gemini writes the answer from them.

The ids and language names must match src/app/perspectives.ts and src/app/languages.ts.
test_app.py checks that they do.
"""

from typing import NamedTuple

from scriptures import BOOKS, themes


class Perspective(NamedTuple):
    name: str
    persona: str
    book: str  # the scripture its quotes come from, and how to name a verse


PERSPECTIVES = {
    "islam": Perspective("Islam", "a knowledgeable Islamic scholar", 'Quran, as "surah:ayah"'),
    "hinduism": Perspective("Hinduism", "a knowledgeable Hindu scholar", 'Bhagavad Gita, as "chapter:verse"'),
    "christianity": Perspective(
        "Christianity", "a knowledgeable Christian theologian", 'Bible, best the New Testament, as "Book chapter:verse"'
    ),
    "buddhism": Perspective(
        "Buddhism", "a knowledgeable Buddhist scholar", "Dhammapada, as one verse number from 1 to 423"
    ),
    "judaism": Perspective(
        "Judaism", "a knowledgeable Jewish rabbi and scholar", 'Hebrew Bible, as "Book chapter:verse"'
    ),
    "sikhism": Perspective(
        "Sikhism", "a knowledgeable Sikh scholar (Giani)", "Guru Granth Sahib, as a number from the list below"
    ),
    "zoroastrianism": Perspective(
        "Zoroastrianism", "a knowledgeable Zoroastrian priest (Dastur)", "Gathas, as a reference from the list below"
    ),
    "jainism": Perspective("Jainism", "a knowledgeable Jain scholar (Muni)", ""),
    "science": Perspective("Science", "a knowledgeable scientist and rational thinker", ""),
}

PERSPECTIVE_IDS = ("all", *PERSPECTIVES)

# English name -> name in its own script (which also tells the model which script to write in)
LANGUAGES = {
    "English": "English", "Hindi": "हिन्दी", "Bengali": "বাংলা", "Telugu": "తెలుగు",
    "Marathi": "मराठी", "Tamil": "தமிழ்", "Gujarati": "ગુજરાતી", "Kannada": "ಕನ್ನಡ",
    "Malayalam": "മലയാളം", "Punjabi": "ਪੰਜਾਬੀ", "Odia": "ଓଡ଼ିଆ", "Assamese": "অসমীয়া",
    "Urdu": "اردو", "Sanskrit": "संस्कृतम्", "Konkani": "कोंकणी", "Maithili": "मैथिली",
    "Dogri": "डोगरी", "Kashmiri": "كشميري", "Sindhi": "سنڌي", "Nepali": "नेपाली",
    "Manipuri": "মৈতৈলোন্", "Santali": "ᱥᱟᱱᱛᱟᱲᱤ", "Bhojpuri": "भोजपुरी",
    "Rajasthani": "राजस्थानी", "Chhattisgarhi": "छत्तीसगढ़ी",
}


# ── First request: which verses fit? ─────────────────────────────────────────

def books_for(perspective: str) -> list[str]:
    """The perspectives in this question that have scripture stored with the app."""
    return [id for id in (PERSPECTIVES if perspective == "all" else [perspective]) if id in BOOKS]


def build_choice(books: list[str]) -> tuple[str, dict]:
    """The instructions for naming verses, and the shape the reply must have."""
    prompt = (
        "You choose scripture passages for an interfaith app. For each book, name the two passages that best "
        "answer the person's latest question, the best one first. Choose passages that speak about the question "
        "itself, can be understood on their own, and would not hurt someone who is suffering. "
        'A passage is one verse, or up to three in a row, like "94:5-6". Name them, do not quote them.\n\n'
        + "\n".join(f"{id}: {PERSPECTIVES[id].book}" for id in books)
        + "\n\ndanger: true only if the person, or someone they write about, may be thinking of suicide or self-harm."
    )
    for id in books:
        if listed := themes(id):
            prompt += f"\n\nList for {id}:\n" + "\n".join(f"{ref} = {theme}" for ref, theme in listed)
    schema = {
        "type": "OBJECT",
        "properties": {
            "danger": {"type": "BOOLEAN"},
            **{id: {"type": "ARRAY", "items": {"type": "STRING"}, "maxItems": 2} for id in books},
        },
        "required": ["danger", *books],
        "propertyOrdering": ["danger", *books],
    }
    return prompt, schema


# ── Second request: write the answer ─────────────────────────────────────────

_STYLE = (
    "Write for ordinary people of every faith and of none, many of them young: short sentences, everyday words, "
    "warm and respectful. Explain a religious term when you use one. Do not write about the readers or their country."
)

_RULES = """
Rules:
- The app shows the passages itself, word for word. Never quote scripture, neither these passages nor others, and never write verse numbers. Say in your own words what a passage means.
- Stay with what a passage really says. If it answers the question only in part, say so and add what the tradition teaches beyond it.
- Never say that one tradition is better or right. If its followers disagree among themselves, say so.
- Never invent studies, numbers or sayings.
- Suffering, illness and suicide are never a punishment. If the person writes about their own pain, comfort comes before teaching.
- Only if the question shows that someone may be in danger, tell them to call Tele-MANAS on 14416 (free, day and night), or 112 in an emergency. Otherwise do not mention helplines."""

# The page shows its helpline box when it meets this line. Used where the first request is skipped.
_CARE = '\n- If the person may be thinking of suicide or self-harm, let your first line be "@@care".'

_NO_PASSAGE = {
    "jainism": "For Jainism there is no passage. Explain what the tradition teaches without quoting.",
    "science": (
        "Science has no scripture. Say what research broadly agrees on, what is uncertain, and which questions "
        "science cannot answer. Name no single studies."
    ),
}


_LAYOUT = (
    "Use exactly this layout. Lines that start with @@ are read by the app: write each on a line of its own, "
    "unchanged. Replace what stands in [square brackets] and never print brackets.\n\n"
)


def _in_language(language: str) -> str:
    if language == "English":
        return ""
    return (
        f"\n\nWrite everything in {language} ({LANGUAGES[language]}), in its own script and in simple words that people "
        "really use. Only the lines that start with @@ stay exactly as they are. Write the LORD of the Hebrew Bible as "
        f"the {language} word for Lord, never as a form of Jehovah: Jews do not speak that name."
    )


def _translation(passage: str, language: str) -> str:
    """Asks for a passage in the reader's language. In English, the stored translation is shown."""
    if language == "English":
        return ""
    return (
        f"> [{passage} in everyday {language}: translate it closely, line by line, from the original where there is "
        "one, without adding, explaining or leaving out anything. Never repeat the words of the original]\n"
    )


def _passage_list(passages: list[dict], names: list[str]) -> str:
    """The passages as Gemini gets to read them."""
    text = "\n\nPassages:"
    for passage, name in zip(passages, names):
        book = PERSPECTIVES[passage["id"]].book.split(",")[0]
        words = "\n".join(filter(None, (passage["original"], passage["english"])))
        text += f"\n\n{name} ({book} {passage['ref']})\n{words}"
    return text


def build_comparison(passages: list[dict], language: str) -> str:
    """Instructions for "All Perspectives": what the traditions share, where they differ, then each of them."""
    names = [passage["id"] for passage in passages]
    sections = "".join(
        f"@@{id}\n[How {p.name} answers the question, in one sentence of at most 15 words]\n"
        + (_translation(f"The {id} passage", language) if id in names else "")
        + f"[Three or four sentences: what {p.name} "
        + ("says about it, and what the passage means]\n" if id in names else "says about it]\n")
        for id, p in PERSPECTIVES.items()
    )
    without = "".join(
        "\n- " + _NO_PASSAGE.get(id, f"For {p.name} no passage was found this time. Explain without quoting.")
        for id, p in PERSPECTIVES.items() if id not in names
    )
    return (
        f"You compare how the world's traditions answer a question, for an interfaith app. {_STYLE}\n\n"
        + _LAYOUT +
        "@@shared\n[What most of the traditions have in common here, in two or three sentences]\n"
        "@@differ\n[Where they really differ, in two or three sentences that name the traditions]\n"
        + sections + _RULES + without + _in_language(language) + _passage_list(passages, names)
    )


def build_answer(perspective: str, passages: list[dict], language: str) -> str:
    """Instructions for an answer from one perspective."""
    p = PERSPECTIVES[perspective]
    names = [f"Passage {number}" for number in range(1, len(passages) + 1)]
    prompt = f"You are {p.persona} and answer questions in an interfaith app. {_STYLE}\n\n{_LAYOUT}"
    if language != "English":
        prompt += "".join(f"@@{name[-1]}\n{_translation(name, language)}" for name in names)
    prompt += (
        "@@answer\n"
        "[150 to 250 words in short paragraphs. First answer the question in one or two sentences. Then explain "
        + ("what the passages say about it" if passages else f"what {p.name} says about it")
        + " and how people live by it. End with one small thing the reader can think about or try today.]\n" + _RULES
    )
    if not passages:
        prompt += _CARE + f"\n- {_NO_PASSAGE.get(perspective, 'No passage was found this time. Explain without quoting.')}"
    return prompt + _in_language(language) + (_passage_list(passages, names) if passages else "")


def build_challenge(perspective: str, language: str) -> str:
    """Instructions for the "Challenge" button, which examines the previous answer."""
    who = "a fair-minded scholar of religion" if perspective == "all" else PERSPECTIVES[perspective].persona
    within = "each tradition" if perspective == "all" else PERSPECTIVES[perspective].name
    return (
        f"You are {who} in an interfaith app. {_STYLE}\n\n"
        "Examine your previous answer critically, in 150 to 250 words: the strongest counterarguments, other "
        f"interpretations within {within}, and what scholars debate. Be fair to every side and begin with the "
        "strongest objection.\n" + _RULES + _CARE + _in_language(language)
    )


CHALLENGE = "Challenge your previous answer."


def build_comfort(perspective: str, language: str) -> str:
    """Instructions for when the first request found that a life may be in danger."""
    tradition = "" if perspective in ("all", "science") else (
        f" They chose {PERSPECTIVES[perspective].name}: one sentence of hope from it, in your own words, is welcome."
    )
    return (
        "The person writing to you may be thinking of suicide or self-harm, or may be worried about someone who is. "
        "Answer them directly and warmly, in simple words, in 100 to 160 words. Say that you are glad they wrote, that "
        "such pain can ease, and that nobody has to carry it alone. Ask them to call Tele-MANAS on 14416 now: it is "
        "free, open day and night, and speaks many Indian languages. In immediate danger they should call 112 or go to "
        "the nearest hospital. Encourage them to stay near someone they trust and away from anything they could hurt "
        "themselves with. Do not judge, do not lecture, quote no scripture, and say nothing about sin, karma, "
        "punishment, life after death or methods. End with one small next step."
        + tradition + _in_language(language)
    )
