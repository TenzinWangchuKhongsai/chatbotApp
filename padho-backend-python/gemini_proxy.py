"""
Gemini API Proxy — keeps the API key on the backend.

SECURITY MEASURES:
- API key(s) are read from env and sent in a header, so they never reach the browser or a logged URL
- The instructions to Gemini live in prompts.py, so callers can't use this as a free general-purpose AI
- All inputs are validated via Pydantic models
- Rate limited per IP
- Users see a generic message; the real cause goes to the server log
"""

import asyncio
import logging
import os

import httpx
from dotenv import load_dotenv
from fastapi import APIRouter, HTTPException, Request, status

from models import ChatRequest
from prompts import build_challenge, build_system_prompt
from rate_limiter import chat_limiter, CHAT_WINDOW, CHAT_MAX

load_dotenv()

log = logging.getLogger("padho.gemini")
router = APIRouter(prefix="/api", tags=["Chat"])

# Primary key first, then any different fallback keys (tried when a key fails or runs out of quota)
_keys = [os.getenv("GEMINI_API_KEY", ""), *os.getenv("GEMINI_API_KEYS_FALLBACK", "").split(",")]
API_KEYS = list(dict.fromkeys(k.strip() for k in _keys if k.strip()))

GEMINI_MODEL = os.getenv("GEMINI_MODEL") or "gemini-3.5-flash-lite"
GEMINI_URL = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent"

# Loading the certificates takes up to a second, so do it once instead of for every question
SSL_CONTEXT = httpx.create_ssl_context()
TIMEOUT = httpx.Timeout(90, connect=10)

ATTEMPTS = 3
RETRYABLE = {408, 429, 500, 502, 503, 504}

# Without thinking, Gemini misquotes scripture more often. "medium" costs a few seconds per answer.
THINKING_LEVEL = "medium"

# These include the thinking. Indian scripts use several times more tokens than English, so the
# limits are generous: one that is too low cuts the answer off mid-sentence.
MAX_TOKENS_SINGLE = 16384
MAX_TOKENS_ALL = 32768

# Religious texts discuss war, sin and the body, which the filters misread as harmful
SAFETY_SETTINGS = [
    {"category": f"HARM_CATEGORY_{name}", "threshold": "BLOCK_NONE"}
    for name in ("HARASSMENT", "HATE_SPEECH", "SEXUALLY_EXPLICIT", "DANGEROUS_CONTENT")
]


def _get_client_ip(request: Request) -> str:
    """Extract client IP, respecting X-Forwarded-For if behind a reverse proxy."""
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def _extract_answer(data: dict) -> str:
    candidate = (data.get("candidates") or [{}])[0]
    parts = candidate.get("content", {}).get("parts", [])
    answer = "".join(part.get("text", "") for part in parts if not part.get("thought")).strip()
    reason = candidate.get("finishReason") or data.get("promptFeedback", {}).get("blockReason")

    if not answer:
        log.warning("Gemini returned no text (%s)", reason)
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            "This question could not be answered. Please try asking it in a different way.",
        )
    if reason == "MAX_TOKENS":
        log.warning("Gemini answer was cut off at the token limit")
    return answer


async def _call_gemini(system_prompt: str, contents: list[dict], max_tokens: int) -> str:
    """Ask Gemini, trying every key and retrying when Google is busy."""
    payload = {
        "system_instruction": {"parts": [{"text": system_prompt}]},
        "contents": contents,
        "generationConfig": {
            "maxOutputTokens": max_tokens,
            "thinkingConfig": {"thinkingLevel": THINKING_LEVEL},
        },
        "safetySettings": SAFETY_SETTINGS,
        "store": False,  # don't keep users' questions in Google's request logs
    }

    if not API_KEYS:
        log.error("GEMINI_API_KEY is not set")

    async with httpx.AsyncClient(verify=SSL_CONTEXT, timeout=TIMEOUT) as client:
        for attempt in range(ATTEMPTS):
            busy = False
            for number, key in enumerate(API_KEYS, start=1):
                try:
                    response = await client.post(GEMINI_URL, json=payload, headers={"x-goog-api-key": key})
                except httpx.ReadTimeout:
                    log.error("Gemini took too long to answer")
                    raise HTTPException(
                        status.HTTP_504_GATEWAY_TIMEOUT, "The answer took too long. Please try again."
                    )
                except httpx.TransportError as e:
                    log.warning("Could not reach Gemini: %s", type(e).__name__)
                    busy = True
                    continue

                if response.status_code == 200:
                    return _extract_answer(response.json())

                log.warning("Gemini key #%d: HTTP %d %s", number, response.status_code, response.text[:300])
                busy = busy or response.status_code in RETRYABLE

            if not busy or attempt == ATTEMPTS - 1:
                break
            await asyncio.sleep(2 ** attempt)

    raise HTTPException(
        status.HTTP_503_SERVICE_UNAVAILABLE,
        "The answer service is not available right now. Please try again in a few minutes.",
    )


@router.post("/chat")
async def chat(req: ChatRequest, request: Request):
    """Answer a question, or challenge the previous answer, from the chosen perspective."""
    if not chat_limiter.is_allowed(f"ip:{_get_client_ip(request)}", CHAT_WINDOW, CHAT_MAX):
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS, "Too many questions at once. Please wait a minute and try again."
        )

    question = build_challenge(req.perspective) if req.challenge else req.question
    contents = [{"role": turn.role, "parts": [{"text": turn.text}]} for turn in req.history]
    contents.append({"role": "user", "parts": [{"text": question}]})

    answer = await _call_gemini(
        build_system_prompt(req.perspective, req.language),
        contents,
        MAX_TOKENS_ALL if req.perspective == "all" else MAX_TOKENS_SINGLE,
    )
    return {"answer": answer}
