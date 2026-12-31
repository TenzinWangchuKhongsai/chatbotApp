"""
Remembers answers, so that a question many people ask is paid for once.

Only the same question counts, apart from capitals, spaces and punctuation. Questions that merely look
alike are not enough: "Should I forgive him?" and "Should I not forgive him?" are close neighbours for a
computer. Short first questions are kept, for 30 days, without the question itself: the key is a hash.
"""

import hashlib
import re
import unicodedata
from collections import OrderedDict
from datetime import datetime, timezone
from pathlib import Path

from pymongo.errors import PyMongoError

import database

LONGEST = 200  # characters. Longer ones are personal stories, which nobody else will send
KEEP = 300     # answers in memory

# After a change to the instructions or the texts, old answers no longer count
_folder = Path(__file__).parent
_EDITION = hashlib.sha256((_folder / "prompts.py").read_bytes() + (_folder / "scriptures.py").read_bytes()).hexdigest()

_memory: OrderedDict[str, dict] = OrderedDict()


def key(question: str, *circumstances: str) -> str:
    """The same for all ways to write a question. Empty if its answer should not be kept."""
    if len(question) > LONGEST:
        return ""
    words = re.sub(r"[\s?!.,;:।॥؟۔'\"“”‘’]+", " ", unicodedata.normalize("NFKC", question).casefold()).strip()
    return hashlib.sha256("\n".join([_EDITION, words, *circumstances]).encode()).hexdigest() if words else ""


def get(key: str) -> dict | None:
    """The kept answer: {"verses": the first event, "text": all of the text}."""
    if key in _memory:
        _memory.move_to_end(key)
        return _memory[key]
    if key and database.answers_collection is not None:
        try:
            if found := database.answers_collection.find_one({"_id": key}):
                _remember(key, found["answer"])
                return found["answer"]
        except PyMongoError:
            pass  # then it is written anew
    return None


def put(key: str, answer: dict) -> None:
    if not key:
        return
    _remember(key, answer)
    if database.answers_collection is not None:
        try:
            database.answers_collection.replace_one(
                {"_id": key}, {"_id": key, "answer": answer, "created_at": datetime.now(timezone.utc)}, upsert=True,
            )
        except PyMongoError:
            pass


def _remember(key: str, answer: dict) -> None:
    _memory[key] = answer
    while len(_memory) > KEEP:
        _memory.popitem(last=False)
