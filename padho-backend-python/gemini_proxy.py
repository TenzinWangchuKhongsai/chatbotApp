"""
Gemini API Proxy — keeps the API key on the backend.

A question takes two requests: Gemini names verses, scriptures.py looks up their words, and Gemini
writes the answer from them. The answer goes to the page piece by piece, as server-sent events:

    {"type": "verses", "passages": [...], "danger": false}    always first
    {"type": "text", "text": "..."}                           many times
    {"type": "restart"}                                       the text so far broke off, a new one follows
    {"type": "done"}  or  {"type": "error", "reason": "busy" | "blocked" | "lost"}

SECURITY MEASURES:
- API key(s) are read from env and sent in a header, so they never reach the browser or a logged URL
- The instructions to Gemini live in prompts.py, so callers can't use this as a free general-purpose AI
- All inputs are validated via Pydantic models
- Rate limited per IP
- Users see a generic message; the real cause goes to the server log
"""

import asyncio
import itertools
import json
import logging
import os
import time
from collections.abc import AsyncIterator

import httpx
from dotenv import load_dotenv
from fastapi import APIRouter, HTTPException, Request, status
from fastapi.responses import StreamingResponse

import prompts
from models import ChatRequest
from rate_limiter import chat_limiter, CHAT_WINDOW, CHAT_MAX
from scriptures import find

load_dotenv()

log = logging.getLogger("padho.gemini")
router = APIRouter(prefix="/api", tags=["Chat"])

# Primary key first, then any different fallback keys (tried when a key fails or runs out of quota)
_keys = [os.getenv("GEMINI_API_KEY", ""), *os.getenv("GEMINI_API_KEYS_FALLBACK", "").split(",")]
API_KEYS = list(dict.fromkeys(k.strip() for k in _keys if k.strip()))

# Google's newest free model is often busy, so a second one stands by
MODELS = list(dict.fromkeys([
    os.getenv("GEMINI_MODEL") or "gemini-3.5-flash-lite",
    os.getenv("GEMINI_MODEL_FALLBACK") or "gemini-3.1-flash-lite",
]))
GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models"

PATIENCE = 3       # seconds to wait for the first words before the next model takes over
BUSY_FOR = 60      # seconds for which a model that failed is tried last
MAX_TOKENS = 16384  # Indian scripts use several times more tokens than English

# Loading the certificates takes up to a second, so do it once instead of for every question
SSL_CONTEXT = httpx.create_ssl_context()
TIMEOUT = httpx.Timeout(20, connect=10)

# Religious texts discuss war, sin and the body, which the filters misread as harmful
SAFETY_SETTINGS = [
    {"category": f"HARM_CATEGORY_{name}", "threshold": "BLOCK_NONE"}
    for name in ("HARASSMENT", "HATE_SPEECH", "SEXUALLY_EXPLICIT", "DANGEROUS_CONTENT")
]

_busy_until: dict[str, float] = {}


class NoAnswer(Exception):
    """The page has a message for each reason, in the language of the reader."""


def _get_client_ip(request: Request) -> str:
    """Extract client IP, respecting X-Forwarded-For if behind a reverse proxy."""
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


async def _pieces(client: httpx.AsyncClient, model: str, key: str, body: dict) -> AsyncIterator[str]:
    """One request to Gemini. Yields the text as it is written."""
    url = f"{GEMINI_URL}/{model}:streamGenerateContent?alt=sse"
    async with client.stream("POST", url, json=body, headers={"x-goog-api-key": key}) as response:
        if response.status_code != 200:
            detail = (await response.aread()).decode("utf-8", "replace")[:300]
            raise httpx.HTTPStatusError(f"HTTP {response.status_code} {detail}", request=response.request, response=response)
        unfinished, reason = "", None
        async for chunk in response.aiter_text():
            *lines, unfinished = (unfinished + chunk).split("\n")
            for line in lines:
                if not line.startswith("data:"):
                    continue
                data = json.loads(line[5:])
                candidate = (data.get("candidates") or [{}])[0]
                parts = (candidate.get("content") or {}).get("parts", [])
                if text := "".join(part.get("text", "") for part in parts if not part.get("thought")):
                    yield text
                reason = candidate.get("finishReason") or data.get("promptFeedback", {}).get("blockReason") or reason
        if not reason:
            raise httpx.RemoteProtocolError("Google broke off the answer")
        if reason != "STOP":
            log.warning("Gemini ended the answer early (%s)", reason)


async def _ask(client: httpx.AsyncClient, system: str, contents: list[dict], **config) -> AsyncIterator[str | None]:
    """
    Gemini's reply, piece by piece. The next key or model takes over from one that fails or is slow.
    All are asked twice before giving up, because Google's busy moments are often short.
    If that happens halfway through a reply, None says that the reply starts over.
    """
    body = {
        "system_instruction": {"parts": [{"text": system}]},
        "contents": contents,
        "generationConfig": {"maxOutputTokens": MAX_TOKENS, "thinkingConfig": {"thinkingLevel": "minimal"}} | config,
        "safetySettings": SAFETY_SETTINGS,
        "store": False,  # don't keep users' questions in Google's request logs
    }
    if not API_KEYS:
        log.error("No Gemini API key is set. Add GEMINI_API_KEY to .env or to the project's settings on Vercel.")

    now = time.monotonic()
    models = sorted(MODELS, key=lambda model: _busy_until.get(model, 0) > now)
    options = list(itertools.product(models, enumerate(API_KEYS, start=1))) * 2
    started = False
    for turn, (model, (number, key)) in enumerate(options, start=1):
        if started:
            yield None
            started = False
        pieces = _pieces(client, model, key, body)
        try:
            # Nothing takes over from the last one, so it gets the time it needs
            piece = await asyncio.wait_for(anext(pieces, None), None if turn == len(options) else PATIENCE)
            while piece is not None:
                started = True
                yield piece
                piece = await anext(pieces, None)
        except (TimeoutError, httpx.HTTPError) as e:
            log.warning("%s with key #%d: %s", model, number, str(e) or type(e).__name__)
            _busy_until[model] = time.monotonic() + BUSY_FOR
            continue
        if not started:
            raise NoAnswer("blocked")
        return
    raise NoAnswer("lost" if started else "busy")


async def _choose(client: httpx.AsyncClient, perspective: str, contents: list[dict]) -> tuple[list[dict], bool]:
    """
    The passages that fit the question, and whether a life may be in danger.
    Gemini only names verses. Their words come from the stored scripture, and names that don't exist are dropped.
    """
    books = prompts.books_for(perspective)
    if not books:
        return [], False
    system, schema = prompts.build_choice(books)
    reply = ""
    async for piece in _ask(client, system, contents, responseMimeType="application/json", responseSchema=schema):
        reply = "" if piece is None else reply + piece
    try:
        choice = json.loads(reply)
        named = {book: [str(ref) for ref in choice[book]] for book in books}
    except (ValueError, KeyError, TypeError):
        log.warning("Gemini's choice of verses was unreadable: %s", reply[:200])
        return [], False

    passages = []
    for book in books:
        found = [passage for ref in named[book] if (passage := find(book, ref))]
        if len(found) < len(named[book]):
            log.info("Not every verse Gemini named exists: %s %.80s", book, named[book])
        # One each to compare the traditions, two for an answer from a single one
        passages += list({passage["ref"]: passage for passage in found}.values())[:1 if perspective == "all" else 2]
    return passages, choice.get("danger") is True


def _event(type: str, **data) -> str:
    return f"data: {json.dumps({'type': type} | data, ensure_ascii=False)}\n\n"


async def _answer(req: ChatRequest) -> AsyncIterator[str]:
    contents = [{"role": turn.role, "parts": [{"text": turn.text}]} for turn in req.history]
    contents.append({"role": "user", "parts": [{"text": prompts.CHALLENGE if req.challenge else req.question}]})
    try:
        async with httpx.AsyncClient(verify=SSL_CONTEXT, timeout=TIMEOUT) as client:
            passages, danger = ([], False) if req.challenge else await _choose(client, req.perspective, contents)
            if danger:
                passages, system = [], prompts.build_comfort(req.perspective, req.language)
            elif req.challenge:
                system = prompts.build_challenge(req.perspective, req.language)
            elif req.perspective == "all":
                system = prompts.build_comparison(passages, req.language)
            else:
                system = prompts.build_answer(req.perspective, passages, req.language)
            yield _event("verses", passages=passages, danger=danger)
            async for piece in _ask(client, system, contents):
                yield _event("restart") if piece is None else _event("text", text=piece)
            yield _event("done")
    except NoAnswer as e:
        yield _event("error", reason=str(e))
    except Exception as e:
        # The page already has part of the answer, so an error can only be sent as an event
        log.error("The answer broke off: %s", type(e).__name__, exc_info=not isinstance(e, httpx.HTTPError))
        yield _event("error", reason="lost")


@router.post("/chat")
async def chat(req: ChatRequest, request: Request):
    """Answer a question, or challenge the previous answer, from the chosen perspective."""
    if not chat_limiter.is_allowed(f"ip:{_get_client_ip(request)}", CHAT_WINDOW, CHAT_MAX):
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS, "Too many questions at once. Please wait a minute and try again."
        )
    # Without X-Accel-Buffering, some proxies collect the whole answer before passing it on
    return StreamingResponse(_answer(req), media_type="text/event-stream", headers={"X-Accel-Buffering": "no"})
