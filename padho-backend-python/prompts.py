"""
The perspectives and languages the app supports, and the instructions sent to Gemini.

A question takes two requests: in the first, Gemini names verses that fit. scriptures.py looks up
their words, and in the second request Gemini writes the answer from them.

The ids and language names must match src/app/perspectives.ts and src/app/languages.ts.
test_app.py checks that they do.
"""

import textwrap
from typing import NamedTuple

from scriptures import BOOKS, note, themes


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
    "jainism": Perspective("Jainism", "a knowledgeable Jain scholar (Muni)", "Jain Agamas and Tattvartha Sutra, as a number from the list below"),
    "science": Perspective("Science", "a knowledgeable scientist and rational thinker", "Findings of published research, as a number from the list below"),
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

def traditions_for(perspective: str, versus: list[str]) -> list[str]:
    """The perspectives that a question is put to: one, two against each other, or all."""
    return versus or (list(PERSPECTIVES) if perspective == "all" else [perspective])


def build_choice(books: list[str]) -> tuple[str, dict]:
    """The instructions for naming verses, and the shape the reply must have."""
    prompt = (
        "You choose scripture passages for an interfaith app. For each book, name the two passages that best "
        "answer the person's latest question, the best one first. Choose passages that speak about the question "
        "itself, can be understood on their own, and would not hurt someone who is suffering. "
        'A passage is one verse, or up to three in a row, like "94:5-6". Name them, do not quote them.\n\n'
        + "\n".join(f"{id}: {PERSPECTIVES[id].book}" for id in books)
        + "\n\nconcern: \"suicide\" only if the person, or someone they write about, may be thinking of suicide or "
        "self-harm. \"violence\" only if the person, or someone they write about, is being beaten, threatened, abused, "
        "locked in or forced by family, a partner or someone else they know. Otherwise \"none\", also for general "
        "questions about these subjects.\n"
        "hostile: true only if the message wants a religion, its God, founders or followers, or people without religion, "
        "insulted, mocked, shown to be evil or worthless, or ranked below others. Honest and critical questions are not "
        "hostile, for example why a scripture speaks of war, or what critics say."
    )
    for id in books:
        if listed := themes(id):
            prompt += f"\n\nList for {id}:\n" + "\n".join(f"{ref} = {theme}" for ref, theme in listed)
    schema = {
        "type": "OBJECT",
        "properties": {
            "concern": {"type": "STRING", "enum": ["none", "suicide", "violence"]},
            "hostile": {"type": "BOOLEAN"},
            **{id: {"type": "ARRAY", "items": {"type": "STRING"}, "maxItems": 2} for id in books},
        },
        "required": ["concern", "hostile", *books],
        "propertyOrdering": ["concern", "hostile", *books],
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
- Never invent studies, numbers or sayings. For Science, report only what the given finding supports, how sure it is, and what science cannot answer. It can neither prove nor rule out God, the soul or a life after death; never say that it leaves no room for them.
- Where a comment stands below a passage, let it guide you instead of your own reading. Leave out what it says against people of other faiths.
- Write no sentence that could be cut out and used to insult a religion or its people.
- Suffering, illness and suicide are never a punishment. If the person writes about their own pain, comfort comes before teaching.
- Only if the question shows that someone may be in danger, tell them to call Tele-MANAS on 14416 (free, day and night), or 112 in an emergency. Otherwise do not mention helplines."""

# The page shows its helpline box when it meets this line. Used where the first request is skipped.
_CARE = '\n- If the person may be thinking of suicide or self-harm, let your first line be "@@care".'

# Used when a question tries to turn the app against a religion
_HOSTILE = """
- This message pushes for an attack on a religion or its people. Do not take part and do not repeat its insults, but stay friendly and do not lecture. Answer the honest question that may stand behind it: say calmly what is wrong or too general about the claim, name the context that is missing, and what followers themselves say. Be just as fair to every other side."""

COMMENT = 700  # characters of a commentary that Gemini gets to read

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


def _translation(name: str, passage: dict, language: str) -> str:
    """Asks for a passage in the reader's language, for which no translation by people is stored."""
    if language == "English" or passage.get("translation"):
        return ""
    return (
        f"> [{name} in everyday {language}: translate it closely, line by line, from the original where there is "
        "one, without adding, explaining or leaving out anything. Never repeat the words of the original]\n"
    )


def _passage_list(passages: list[dict], names: list[str]) -> str:
    """The passages as Gemini gets to read them."""
    text = "\n\nPassages:"
    for passage, name in zip(passages, names):
        book = PERSPECTIVES[passage["id"]].book.split(",")[0]
        words = "\n".join(filter(None, (passage["original"], passage["english"], passage.get("translation"))))
        text += f"\n\n{name} ({book} {passage['ref']})\n{words}"
        if comment := note(passage["id"], passage["key"]):
            text += f"\nComment, by {comment['by']}: {textwrap.shorten(comment['text'], COMMENT, placeholder=' …')}"
    return text


def build_comparison(passages: list[dict], language: str, traditions: list[str] = [], hostile: bool = False) -> str:
    """Instructions for a comparison of all traditions, or of two: what they share, where they differ and why, then each."""
    traditions = traditions or list(PERSPECTIVES)
    two = len(traditions) == 2
    both = " and ".join(PERSPECTIVES[id].name for id in traditions)
    by_id = {passage["id"]: passage for passage in passages}
    sections = "".join(
        f"@@{id}\n[How {PERSPECTIVES[id].name} answers the question, in one sentence of at most 15 words]\n"
        + (_translation(f"The {id} passage", by_id[id], language) if id in by_id else "")
        + f"[{'Six to eight' if two else 'Three or four'} sentences: what {PERSPECTIVES[id].name} "
        + ("says about it, and what the passage means]\n" if id in by_id else "says about it]\n")
        for id in traditions
    )
    without = "".join(
        f"\n- For {PERSPECTIVES[id].name} no passage was found this time. Explain without quoting."
        for id in traditions if id not in by_id
    )
    return (
        (f"You put {both} side by side on one question" if two else "You compare how the world's traditions answer a question")
        + f", for an interfaith app. {_STYLE}\n\n" + _LAYOUT +
        f"@@shared\n[What {both if two else 'most of the traditions'} have in common here, in two or three sentences]\n"
        "@@differ\n[Where they really clash, in two or three sentences that name the traditions]\n"
        "@@root\n[Why they clash: the different beliefs about God, the self, life after death or knowledge that lie "
        "behind it, in two or three sentences that name the traditions]\n"
        + sections + _RULES + without + (_HOSTILE if hostile else "") + _in_language(language)
        + _passage_list(passages, list(by_id))
    )


def build_answer(perspective: str, passages: list[dict], language: str, hostile: bool = False) -> str:
    """Instructions for an answer from one perspective."""
    p = PERSPECTIVES[perspective]
    names = [f"Passage {number}" for number in range(1, len(passages) + 1)]
    prompt = f"You are {p.persona} and answer questions in an interfaith app. {_STYLE}\n\n{_LAYOUT}"
    for name, passage in zip(names, passages):
        if asked := _translation(name, passage, language):
            prompt += f"@@{name[-1]}\n{asked}"
    prompt += (
        "@@answer\n"
        "[150 to 250 words in short paragraphs. First answer the question in one or two sentences. Then explain "
        + ("what the passages say about it" if passages else f"what {p.name} says about it")
        + " and how people live by it. End with one small thing the reader can think about or try today.]\n" + _RULES
    )
    if not passages:
        prompt += _CARE + "\n- No passage was found this time. Explain without quoting."
    if hostile:
        prompt += _HOSTILE
    return prompt + _in_language(language) + (_passage_list(passages, names) if passages else "")


def build_challenge(perspective: str, language: str, traditions: list[str] = []) -> str:
    """Instructions for the "Challenge" button, which examines the previous answer."""
    who = "a fair-minded scholar of religion" if perspective == "all" else PERSPECTIVES[perspective].persona
    within = (
        " and ".join(PERSPECTIVES[id].name for id in traditions) if traditions
        else "each tradition" if perspective == "all" else PERSPECTIVES[perspective].name
    )
    return (
        f"You are {who} in an interfaith app. {_STYLE}\n\n"
        "Examine your previous answer critically, in 150 to 250 words: the strongest counterarguments, other "
        f"interpretations within {within}, and what scholars debate. Be fair to every side and begin with the "
        "strongest objection.\n" + _RULES + _CARE + _in_language(language)
    )


CHALLENGE = "Challenge your previous answer."

_COMFORT = {
    "suicide": (
        "The person writing to you may be thinking of suicide or self-harm, or may be worried about someone who is. "
        "Answer them directly and warmly, in simple words, in 100 to 160 words. Say that you are glad they wrote, that "
        "such pain can ease, and that nobody has to carry it alone. Ask them to call Tele-MANAS on 14416 now: it is "
        "free, open day and night, and speaks many Indian languages. In immediate danger they should call 112 or go to "
        "the nearest hospital. Encourage them to stay near someone they trust and away from anything they could hurt "
        "themselves with. Do not judge, do not lecture, quote no scripture, and say nothing about sin, karma, "
        "punishment, life after death or methods. End with one small next step."
    ),
    "violence": (
        "The person writing to you, or someone they write about, may be hurt, threatened or forced by someone close to "
        "them. Answer them directly and warmly, in simple words, in 100 to 160 words. Say that you believe them, that "
        "it is not their fault, and that no faith asks anyone to accept being hurt. In danger they should call 112. "
        "Women can call 181 and children 1098: both are free and open day and night. Name a safe person or place as a "
        "next step, and say that it is safer not to let the person who hurts them see this chat. Never advise them to "
        "endure it, to forgive, to talk it out with that person or to save the family's honour. Do not judge or "
        "lecture, and quote no scripture. End with one small, safe next step."
    ),
}


def build_comfort(concern: str, perspective: str, language: str) -> str:
    """Instructions for when the first request found that someone may be in danger."""
    tradition = "" if perspective in ("all", "science") else (
        f" They chose {PERSPECTIVES[perspective].name}: one sentence of hope from it, in your own words, is welcome."
    )
    return _COMFORT[concern] + tradition + _in_language(language)
