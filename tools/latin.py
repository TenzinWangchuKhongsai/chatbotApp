"""
Writes Arabic and Hebrew with all their vowel signs in Latin letters, so that someone who can't read
the script can say the words. build_scriptures.py uses it for the Quran and the Hebrew Bible.
"""

import re
import unicodedata

# ── Arabic ───────────────────────────────────────────────────────────────────

ARABIC = dict(zip(
    "بتثجحخدذرزسشصضطظعغفقكلمنهويةءأإؤئ",
    "b t th j ḥ kh d dh r z s sh ṣ ḍ ṭ ẓ ʿ gh f q k l m n h w y t ʾ ʾ ʾ ʾ ʾ".split(),
))
SHORT = {"\u064e": "a", "\u064f": "u", "\u0650": "i", "\u064b": "an", "\u064c": "un", "\u064d": "in",
         "\u08f0": "an", "\u08f1": "un", "\u08f2": "in", "\u0657": "un", "\u0656": "in", "\u065e": "an"}
LONG = {"a": "ā", "i": "ī", "u": "ū"}
SHADDA, SUKUN, DAGGER, HAMZA = "\u0651", "\u0652\u06e1", "\u0670", "\u0654"
# The letters that stand alone at the beginning of some chapters are read by their names
NAMES = dict(zip("الموركهيعصطسحقن", "alif lām mīm wāw rā kāf hā yā ʿayn ṣād ṭā sīn ḥā qāf nūn".split()))


def _arabic_word(word: str, after_vowel: bool) -> str:
    letters = re.findall(r"([ء-غف-يٱـ])([^ء-غف-يٱـ]*)", word)
    if letters and not any(mark in SHORT or mark in SHADDA + SUKUN + DAGGER for _, marks in letters for mark in marks):
        return " ".join(NAMES.get(letter, "") for letter, _ in letters)

    out = ""
    for i, (letter, marks) in enumerate(letters):
        vowel = next((SHORT[mark] for mark in marks if mark in SHORT), "")
        after = letters[i + 1] if i + 1 < len(letters) else ("", "")
        if letter == "ٱ":
            if letters[i + 1:i + 2] and after[0] == "ل" and not set(after[1]) & set(SHORT):
                out += "l-" if after_vowel and not out else "l-" if out else "al-"
            elif not out and not after_vowel:
                third = letters[i + 2][1] if i + 2 < len(letters) else ""
                # alladhī, allatī and their plurals begin with a, verbs with i or u
                out += "a" if after[0] == "ل" else "u" if "\u064f" in third else "i"
            continue
        if letter == "ل" and i and letters[i - 1][0] == "ٱ" and not vowel and SHADDA not in marks:
            if SHADDA in after[1] and after[0] != "ل":  # a sun letter swallows the l
                out = out[:-2] + ARABIC.get(after[0], "") + "-"
            continue
        if letter == "ى" and (vowel or set(marks) & set(SHADDA + SUKUN) or out[-1:] == "i"):
            letter = "ي"
        if HAMZA in marks:
            out += ("ʾ" if out else "") + vowel
        elif letter in "اىـ" and not vowel:
            if letter != "ـ" and out.endswith("a") and DAGGER not in marks:
                out = out[:-1] + "ā"
        elif letter in "وي" and not vowel and SHADDA not in marks and not set(marks) & set(SUKUN) and out[-1:] == {"و": "u", "ي": "i"}[letter]:
            out = out[:-1] + LONG[out[-1]]
        elif letter in "وي" and not vowel and DAGGER in marks:
            pass  # only carries the long a
        elif letter == "آ":
            out = out[:-1] + "ā" if out.endswith("a") else out + "ā"
        elif letter in ARABIC:
            sound = ARABIC[letter]
            if letter in "أإءؤئ" and not out:
                sound = ""
            doubled = SHADDA in marks and i and not out.endswith("-")
            out += (sound + sound if doubled else sound) + vowel
        elif letter == "ا":
            out += vowel
        if DAGGER in marks:
            out = out[:-1] + "ā" if out.endswith("a") else out + "ā"
        if "\u06e5" in marks and out.endswith("u") or "\u06e6" in marks and out.endswith("i"):
            out = out[:-1] + LONG[out[-1]]
    if re.sub("[^ء-غف-يٱ]", "", word).endswith(("لله", "للهم")):  # the word Allah is written without its long a
        out = re.sub("l-?lah", "llāh", out)
    return out


def arabic(text: str) -> str:
    lines = []
    for line in unicodedata.normalize("NFC", text).split(" / "):
        words = []
        for word in line.split():
            said = _arabic_word(word, bool(words) and words[-1][-1:] in "aiuāīū")
            if said:
                words.append(said)
        line = " ".join(words)
        lines.append(line[:1].upper() + line[1:])
    return " / ".join(lines)


# ── Hebrew ───────────────────────────────────────────────────────────────────

HEBREW = dict(zip("אבגדהוזחטיכךלמםנןסעפףצץקרשת", "' v g d h v z ḥ t y kh kh l m m n n s ' f f ts ts k r sh t".split()))
POINTS = {"\u05b0": "", "\u05b1": "e", "\u05b2": "a", "\u05b3": "o", "\u05b4": "i", "\u05b5": "e", "\u05b6": "e",
          "\u05b7": "a", "\u05b8": "a", "\u05b9": "o", "\u05ba": "o", "\u05bb": "u", "\u05c7": "o"}
SHEVA, DAGESH, SIN = "\u05b0", "\u05bc", "\u05c2"


def _hebrew_word(word: str) -> str:
    plain = re.sub("[^א-ת]", "", word)
    if plain.endswith("יהוה") and len(plain) <= 6:  # the name of God is not spoken: readers say "Adonai"
        before = {"": "", "ל": "la", "ב": "ba", "מ": "me", "ו": "va", "כ": "ka", "ש": "she", "ה": "ha"}
        return "".join(before.get(letter, "") for letter in plain[:-4]) + "Adonai"
    if plain == "כל" and "\u05b9" not in word:
        return "kol"
    letters = re.findall("([א-ת])([^א-ת]*)", word)
    out = ""
    for i, (letter, marks) in enumerate(letters):
        vowel = next((POINTS[mark] for mark in marks if mark in POINTS and mark != SHEVA), "")
        last = i == len(letters) - 1
        sound = HEBREW[letter]
        spoken = out[-1:] in tuple("aeiou")
        if letter == "ו" and DAGESH in marks and not vowel and SHEVA not in marks and not spoken:
            out += "u"
            continue
        if letter == "ו" and vowel == "o" and not spoken and i:
            out += "o"
            continue
        if letter == "י" and not vowel and SHEVA not in marks and DAGESH not in marks and out[-1:] in ("i", "e"):
            continue
        if letter == "ה" and last and not vowel and DAGESH not in marks:
            continue
        if letter == "א" and not vowel:
            continue
        if letter == "ש" and SIN in marks:
            sound = "s"
        if DAGESH in marks and letter in "בכךפף":
            sound = {"ב": "b", "כ": "k", "ך": "k", "פ": "p", "ף": "p"}[letter]
        if sound == "'" and (not out or last):
            sound = ""
        if last and vowel == "a" and "\u05b7" in marks and letter in "חעה" and out:
            out += "a" + sound
            continue
        if DAGESH in marks and spoken and letter not in "הוח" and len(sound) == 1:
            sound += sound
        out += sound + vowel
        if SHEVA in marks and not last:
            following = letters[i + 1][1]
            previous_silent = i > 0 and SHEVA in letters[i - 1][1]
            if i == 0 or previous_silent or (DAGESH in marks and spoken and SHEVA not in following):
                out += "e"
    return out


def hebrew(text: str) -> str:
    text = unicodedata.normalize("NFD", text)
    text = re.sub("[\u0591-\u05af\u05bd\u05bf\u05c0\u05c1\u05c4\u05c5\u034f\u200d]", "", text)
    lines = []
    for line in text.split(" / "):
        words = [_hebrew_word(word) for word in re.split(r"[\s\u05be]+", re.sub(r"\{.\}|\([^)]*\)", "", line)) if re.search("[א-ת]", word)]
        line = " ".join(filter(None, words))
        lines.append(line[:1].upper() + line[1:])
    return " / ".join(lines)
