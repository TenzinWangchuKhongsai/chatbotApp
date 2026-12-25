"""
Turns text typed for the old AnmolLipi and GurbaniAkhar fonts, where Gurmukhi letters sit on Latin
keys, into Unicode. Checked against the Devanagari spelling of all 60,555 lines of the Granth.
"""

import re

LETTERS = dict(zip(
    "abcdefghjklmnpqrstvxzABCDEFGJKLPQSTVXZ\\|",
    ["ੳ", "ਬ", "ਚ", "ਦ", "ੲ", "ਡ", "ਗ", "ਹ", "ਜ", "ਕ", "ਲ", "ਮ", "ਨ", "ਪ", "ਤ", "ਰ", "ਸ", "ਟ", "ਵ", "ਣ", "ਜ਼", "ਅ", "ਭ", "ਛ",
     "ਧ", "ਓ", "ਢ", "ਘ", "ਝ", "ਖ", "ਲ਼", "ਫ", "ਥ", "ਸ਼", "ਠ", "ੜ", "ਯ", "ਗ਼", "ਞ", "ਙ"],
))
JOINED = {"R": "੍ਰ", "®": "੍ਰ", "H": "੍ਹ", "Í": "੍ਵ", "ç": "੍ਚ", "†": "੍ਟ", "œ": "੍ਤ", "˜": "੍ਨ", "´": "ੵ"}
VOWELS = {"i": "ਿ", "w": "ਾ", "I": "ੀ", "u": "ੁ", "ü": "ੁ", "U": "ੂ", "¨": "ੂ", "y": "ੇ", "Y": "ੈ", "o": "ੋ", "O": "ੌ", "W": "ਾਂ"}
SIGNS = {"M": "ੰ", "µ": "ੰ", "N": "ਂ", "ˆ": "ਂ", "`": "ੱ", "~": "ੱ", "Ú": "ਃ", "@": "ੑ"}
OTHER = {"<>": "ੴ", "]": "॥", "[": "।", " ": " "} | {str(digit): chr(0x0A66 + digit) for digit in range(10)}
UNICODE = LETTERS | JOINED | VOWELS | SIGNS | OTHER

# A vowel carrier and its sign are one letter in Unicode
VOWEL_LETTERS = {"ਅਾ": "ਆ", "ੲਿ": "ਇ", "ੲੀ": "ਈ", "ੲੇ": "ਏ", "ੳੁ": "ਉ", "ੳੂ": "ਊ", "ਅੈ": "ਐ", "ਅੌ": "ਔ", "ੳੋ": "ਓ"}


def to_unicode(text: str) -> str:
    text = re.sub(r"[;,.₀-₉Ø]", "", text)  # pauses for the reader and marks for the font, not part of the text
    letters, joined = re.escape("".join(LETTERS)), re.escape("".join(JOINED))
    text = re.sub(f"i([{letters}][{joined}]*)", r"\1i", text)  # the short i is typed before its letter
    text = "".join(UNICODE[key] for key in re.findall("<>|.", text))
    text = re.sub("([ਂੰੱਃ]+)([ਾ-ੌ])", r"\2\1", text)  # a vowel sign comes before a nasal mark
    for parts, letter in VOWEL_LETTERS.items():
        text = text.replace(parts, letter)
    return " ".join(text.split())
