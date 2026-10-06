"""
Gemini API Proxy — keeps the API key on the backend.

SECURITY MEASURES:
- Gemini API key(s) read from env, never exposed to frontend
- API key rotation: tries all configured keys on quota/rate-limit errors
- All inputs validated and sanitized via Pydantic models
- Rate limited per IP
- Response parsing strips unexpected fields
- Generic errors — never leaks API key or internal details
"""

import os
import json
import asyncio
import httpx
from fastapi import APIRouter, HTTPException, Request, status
from dotenv import load_dotenv

from models import ChatRequest, CounterChatRequest
from rate_limiter import chat_limiter, CHAT_WINDOW, CHAT_MAX

load_dotenv()

router = APIRouter(prefix="/api", tags=["Chat"])

# ── API Key Pool ─────────────────────────────────────────────────────────────
# Load primary key + any fallback keys into a rotation pool
_primary = os.getenv("GEMINI_API_KEY", "").strip()
_fallbacks_raw = os.getenv("GEMINI_API_KEYS_FALLBACK", "").strip()
_fallbacks = [k.strip() for k in _fallbacks_raw.split(",") if k.strip()]

# Build the deduplicated key pool: primary first, then fallbacks
_all_keys: list[str] = []
if _primary:
    _all_keys.append(_primary)
for k in _fallbacks:
    if k not in _all_keys:
        _all_keys.append(k)

GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent"
ENVIRONMENT = os.getenv("ENVIRONMENT", "development")

FOUNDER_NAME = "Tenzin Wangchu Khongsai"

# Allowed religion keys for validation
ALLOWED_RELIGIONS = {
    "islam", "hinduism", "christianity", "buddhism",
    "judaism", "sikhism", "zoroastrianism", "jainism", "science"
}


def _get_client_ip(request: Request) -> str:
    """Extract client IP, respecting X-Forwarded-For if behind a reverse proxy."""
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def _parse_gemini_json(raw_text: str) -> dict:
    """Safely parse JSON from Gemini response, stripping markdown fences."""
    cleaned = raw_text.replace("```json", "").replace("```", "").strip()
    s = cleaned.find("{")
    e = cleaned.rfind("}")
    if s != -1 and e != -1:
        cleaned = cleaned[s:e + 1]

    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        return {}


async def _call_gemini_with_key(
    api_key: str,
    prompt: str,
    temperature: float = 0.4,
    max_tokens: int = 8192
) -> str:
    """
    Make a single Gemini API call with a specific key.
    Returns the raw text response.
    Raises HTTPException on hard errors, or ValueError on quota/rate-limit (triggering rotation).
    """
    url = f"{GEMINI_URL}?key={api_key}"

    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": temperature,
            "maxOutputTokens": max_tokens
        }
    }

    try:
        async with httpx.AsyncClient(timeout=28.0) as client:
            response = await client.post(
                url,
                json=payload,
                headers={"Content-Type": "application/json"}
            )

        # Quota / rate limit errors → try next key
        if response.status_code in (429, 503):
            raise ValueError(f"Key quota/rate-limit (HTTP {response.status_code})")

        if response.status_code != 200:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="An unexpected error occurred."
            )

        data = response.json()
        raw_text = data["candidates"][0]["content"]["parts"][0]["text"]
        return raw_text

    except httpx.TimeoutException:
        raise ValueError("Key timed out")
    except HTTPException:
        raise
    except Exception as e:
        raise ValueError(f"Key call failed: {e}")


async def _call_gemini(prompt: str, temperature: float = 0.4, max_tokens: int = 8192) -> str:
    """
    Call the Gemini API using the key pool with automatic fallback/rotation.
    Tries all available keys before giving up.

    SECURITY: API keys are injected server-side, never sent to the client.
    """
    if not _all_keys:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Service temporarily unavailable."
        )

    last_error: Exception = HTTPException(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        detail="Service temporarily unavailable."
    )

    for i, api_key in enumerate(_all_keys):
        try:
            result = await _call_gemini_with_key(api_key, prompt, temperature, max_tokens)
            # If this wasn't the primary key, log it (dev only)
            if ENVIRONMENT == "development" and i > 0:
                print(f"[INFO] Gemini responded using fallback key #{i + 1}")
            return result
        except ValueError as ve:
            # Quota/rate-limit or timeout — try next key
            if ENVIRONMENT == "development":
                print(f"[WARN] Key #{i + 1} failed: {ve}. Trying next key...")
            last_error = ve
            continue
        except HTTPException:
            raise
        except Exception as e:
            last_error = e
            continue

    # All keys exhausted
    raise HTTPException(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        detail="Service temporarily unavailable. Please try again shortly."
    )


# ── Main Chat Endpoint ──────────────────────────────────────────────────────

@router.post("/chat")
async def chat(req: ChatRequest, request: Request):
    """
    Proxy endpoint for religious wisdom queries.
    Frontend calls this instead of Gemini directly.
    """
    client_ip = _get_client_ip(request)

    # Rate limit by IP
    if not chat_limiter.is_allowed(f"ip:{client_ip}", CHAT_WINDOW, CHAT_MAX):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many requests. Please slow down."
        )

    question = req.question
    language = req.language

    prompt = f"""You are a warm, wise storyteller of comparative religion AND psychology/science for the app "Padho Aur Shikho India.faith", created by {FOUNDER_NAME}.

Your job is to answer ANY question from 9 perspectives:
1-8. The 8 world religions (Islam, Hinduism, Christianity, Buddhism, Judaism, Sikhism, Zoroastrianism, Jainism) — with real scripture citations.
9. SCIENCE — a psychology/scientific perspective backed by real research, studies, or established psychological theories.

WRITING STYLE — THIS IS CRITICAL:
- Write like you're explaining to a curious friend, NOT like a textbook or academic paper.
- Avoid dry, robotic, encyclopedia-style sentences.
- Start with the CORE MESSAGE in plain simple words first, then back it up with the teaching.
- Use everyday language. Avoid jargon unless you immediately explain it.
- Make the person FEEL the wisdom, not just read facts.
- Each answer should feel like a small piece of advice from a wise elder — direct, warm, relatable.
- Use simple analogies or examples where helpful.
- Avoid starting every answer the same way (don't always begin with "According to..." or "In [religion]...").

BAD EXAMPLE (too boring/academic):
"Hinduism posits that the eternal soul (Atman) is indestructible and not subject to birth or death, as elucidated in the Bhagavad Gita."

GOOD EXAMPLE (clear and relatable):
"Your soul never really dies — think of it like changing clothes, not ending a story. The Gita teaches that what makes you 'you' is eternal, so death isn't an ending, just a transition."

STRICT RULES:
- Your ENTIRE response must be ONLY valid JSON
- Start directly with {{ and end with }}
- No text before or after JSON, no markdown, no backticks
- All 9 keys must always be present
- Each answer: 2-4 sentences, conversational and warm
- Religious sources: real scripture with chapter/verse
- Science source: real researcher name, study, or psychological theory/concept

JSON format:
{{
  "islam":           {{"answer": "...", "source": "Quran X:Y; Hadith..."}},
  "hinduism":        {{"answer": "...", "source": "Bhagavad Gita X.Y..."}},
  "christianity":    {{"answer": "...", "source": "Romans X:Y..."}},
  "buddhism":        {{"answer": "...", "source": "Dhammapada verse X..."}},
  "judaism":         {{"answer": "...", "source": "Talmud, Tractate X..."}},
  "sikhism":         {{"answer": "...", "source": "Guru Granth Sahib, Ang X"}},
  "zoroastrianism":  {{"answer": "...", "source": "Avesta, Yasna X..."}},
  "jainism":         {{"answer": "...", "source": "Tattvartha Sutra X.Y..."}},
  "science":         {{"answer": "...", "source": "Researcher name / Study / Theory"}}
}}

Question: {question}

IMPORTANT: Respond in {language} language. All answers and sources must be written in {language}."""

    raw_text = await _call_gemini(prompt, temperature=0.4, max_tokens=8192)
    parsed = _parse_gemini_json(raw_text)

    # Validate response shape — only return known religion keys with expected fields
    sanitized = {}
    for key in ALLOWED_RELIGIONS:
        if key in parsed and isinstance(parsed[key], dict):
            sanitized[key] = {
                "answer": str(parsed[key].get("answer", ""))[:2000],
                "source": str(parsed[key].get("source", ""))[:500]
            }
        else:
            sanitized[key] = {
                "answer": f"Unable to generate a response for this perspective. Please try again.",
                "source": ""
            }

    return {"answers": sanitized}


# ── Counter/Challenge Chat Endpoint ──────────────────────────────────────────

@router.post("/chat/counter")
async def chat_counter(req: CounterChatRequest, request: Request):
    """
    Proxy endpoint for counter/challenge queries against a specific religion's answer.
    """
    client_ip = _get_client_ip(request)

    # Rate limit by IP
    if not chat_limiter.is_allowed(f"ip:{client_ip}", CHAT_WINDOW, CHAT_MAX):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many requests. Please slow down."
        )

    prompt = f"""You are a warm, knowledgeable scholar of {req.religion_name} for "Padho Aur Shikho India.faith".

The user has pressed the "Challenge Answer" button because they disagree, are confused, or want deeper clarification.

Your job:
- Defend {req.religion_name}'s position using authentic scripture.
- Be friendly, confident, and conversational.
- Speak like you're talking to a curious friend.
- Never sound defensive, angry, or preachy.
- Start by directly responding to the user's challenge.
- Then ask ONE thought-provoking follow-up question that encourages the user to continue the discussion.
- Make the user feel that their doubts are welcome and can be explored together.
- Keep the response brief (2-4 sentences).

Q: "{req.original_question}"

Your answer:
"{req.original_answer}"

Challenge:
"{req.counter_question}"

Return JSON only:
{{
  "answer": "your defence here. End with a friendly follow-up question.",
  "source": "scripture reference"
}}"""

    raw_text = await _call_gemini(prompt, temperature=0.5, max_tokens=2048)
    parsed = _parse_gemini_json(raw_text)

    # Sanitize response
    answer = str(parsed.get("answer", raw_text))[:2000] if parsed else raw_text[:2000]
    source = str(parsed.get("source", ""))[:500] if parsed else ""

    return {
        "answer": answer,
        "source": source
    }
