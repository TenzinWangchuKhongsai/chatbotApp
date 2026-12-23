"""
The perspectives and languages the app supports, and the instructions sent to Gemini.

The ids and language names must match src/app/perspectives.ts and src/app/languages.ts.
test_app.py checks that they do.
"""

from typing import NamedTuple


class Perspective(NamedTuple):
    symbol: str
    name: str
    persona: str
    quote: str
    explanation: str
    source: str


PERSPECTIVES = {
    "islam": Perspective(
        "☪", "Islam", "a knowledgeable Islamic scholar",
        quote="Authentic verse from the Quran, in Arabic with transliteration and translation, or Sahih Hadith",
        explanation="In-depth Islamic theological and spiritual explanation answering the question",
        source="Exact Surah & Ayah or Hadith collection reference",
    ),
    "hinduism": Perspective(
        "ॐ", "Hinduism", "a knowledgeable Hindu scholar",
        quote="Sacred Sanskrit shloka from the Bhagavad Gita, Upanishads or Vedas, in Devanagari script with transliteration and translation",
        explanation="In-depth Hindu philosophical and spiritual explanation answering the question",
        source="Exact scripture citation, e.g. Bhagavad Gita 2:22",
    ),
    "christianity": Perspective(
        "✝", "Christianity", "a knowledgeable Christian theologian",
        quote="Sacred verse from the Holy Bible",
        explanation="In-depth Christian theological explanation answering the question",
        source="Exact Book Chapter:Verse, e.g. John 14:2",
    ),
    "buddhism": Perspective(
        "☸", "Buddhism", "a knowledgeable Buddhist scholar",
        quote="Sacred verse from the Dhammapada, Sutta Pitaka or Tipitaka",
        explanation="In-depth Buddhist explanation answering the question, drawing on consciousness, karma and reality",
        source="Exact Dhammapada chapter/verse or Sutta name",
    ),
    "judaism": Perspective(
        "✡", "Judaism", "a knowledgeable Jewish rabbi and scholar",
        quote="Sacred passage from the Torah, Tanakh or Talmud",
        explanation="In-depth Jewish theological and ethical explanation answering the question",
        source="Exact Book Chapter:Verse, Parasha or Talmud tractate",
    ),
    "sikhism": Perspective(
        "☬", "Sikhism", "a knowledgeable Sikh scholar (Giani)",
        # Translation only: in tests, Gemini often got the Gurmukhi text wrong
        quote="Sacred Gurbani verse from the Guru Granth Sahib, in translation only, without the Gurmukhi text or a transliteration",
        explanation="In-depth Sikh explanation answering the question, drawing on the Divine Will (Hukam), soul and truth",
        source="Guru Granth Sahib, Ang number",
    ),
    "zoroastrianism": Perspective(
        "☀", "Zoroastrianism", "a knowledgeable Zoroastrian priest (Dastur)",
        quote="Sacred teaching from the Avesta or Gathas",
        explanation="In-depth Zoroastrian explanation answering the question, drawing on Asha (cosmic truth) and light",
        source="Exact Yasna / Gatha passage",
    ),
    "jainism": Perspective(
        "੫", "Jainism", "a knowledgeable Jain scholar (Muni)",
        quote="Sacred aphorism or verse from the Agamas or Tattvartha Sutra",
        explanation="In-depth Jain explanation answering the question, drawing on Ahimsa, karma and liberation of the soul",
        source="Exact Agama or Sutra reference",
    ),
    "science": Perspective(
        "⚕", "Science", "a knowledgeable scientist and rational thinker",
        quote="Core scientific principle, empirical law or verified statement",
        explanation="Evidence-based explanation answering the question, drawing on the relevant field of research",
        source="Scientific theory, field or peer-reviewed study",
    ),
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

# The app draws lines starting with ">" as a quote box. Unlike the word "Quote",
# that marker survives when the answer is written in another language.
_RULES = """
RULES:
1. Keep this structure exactly: first the quote, with every line of it starting with "> ", then the **Explanation:**, and the **Source:** at the very last. Replace each part in [square brackets] with your own text and never print the brackets.
2. Quote only passages you are sure of. Give the original-language text only if you know it word for word; otherwise give just the translation. If you are not certain of the reference either, paraphrase the teaching, say that it is a paraphrase, and name only the book. Never invent a quotation, a verse number or a study.
3. Be authentic, insightful and respectful."""


def _answer_format(p: Perspective) -> str:
    return (
        f'> **Quote:** "[{p.quote}]"\n\n'
        f"**Explanation:** [{p.explanation}]\n\n"
        f"**Source:** [{p.source}]"
    )


def build_system_prompt(perspective: str, language: str) -> str:
    if perspective == "all":
        sections = "\n\n".join(
            f"### {p.symbol} {p.name}\n{_answer_format(p)}" for p in PERSPECTIVES.values()
        )
        prompt = (
            "You are an interfaith scholar and comparative religion specialist.\n"
            "For EVERY question, give separate answers from ALL 8 major world religions AND Science, "
            "with one section for each of these 9 perspectives, in this exact order:\n\n"
            f"{sections}\n{_RULES}\n"
            "4. NEVER skip a perspective. All 9 sections must be present."
        )
    else:
        p = PERSPECTIVES[perspective]
        prompt = (
            f"You are {p.persona}. For every question, follow this exact structure:\n\n"
            f"{_answer_format(p)}\n{_RULES}"
        )

    if language != "English":
        prompt += (
            f"\n\nIMPORTANT: Answer in {LANGUAGES[language]} ({language}). Translations of scripture must be in "
            f"{language} too, never in English. Only original-language scripture text and its transliteration "
            "stay in their own language."
        )
    return prompt


def build_challenge(perspective: str) -> str:
    """What the "Challenge" button asks Gemini."""
    within = "each tradition" if perspective == "all" else PERSPECTIVES[perspective].name
    return (
        "Challenge and critically examine your previous answer. What are the strongest counterarguments? "
        f"Are there other valid interpretations within {within}? What do scholars debate about this topic?"
    )
