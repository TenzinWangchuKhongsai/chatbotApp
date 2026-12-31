import re
from typing import Literal

from pydantic import BaseModel, Field, field_validator

from prompts import LANGUAGES, PERSPECTIVE_IDS, PERSPECTIVES


# ── Constants ────────────────────────────────────────────────────────────────
_EMAIL_REGEX = re.compile(
    r"^[a-zA-Z0-9][a-zA-Z0-9._%+\-]*@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}$"
)
_EMAIL_MAX_LEN = 254           # RFC 5321
_PASSWORD_MIN_LEN = 12
_PASSWORD_MAX_BYTES = 72       # bcrypt can't hash more; it raises an error for longer passwords
_OTP_REGEX = re.compile(r"^\d{6}$")


# ── Validators (reusable) ───────────────────────────────────────────────────

def _validate_email(v: str) -> str:
    v = v.strip().lower()
    if len(v) > _EMAIL_MAX_LEN:
        raise ValueError("Invalid input.")
    if not _EMAIL_REGEX.match(v):
        raise ValueError("Invalid input.")
    return v


def _validate_password(v: str) -> str:
    if len(v) < _PASSWORD_MIN_LEN:
        raise ValueError(f"Password must be at least {_PASSWORD_MIN_LEN} characters long.")
    if len(v.encode()) > _PASSWORD_MAX_BYTES:
        raise ValueError("Password is too long.")
    return v


# ── Request Models ──────────────────────────────────────────────────────────

class SendOTPRequest(BaseModel):
    email: str

    @field_validator('email')
    @classmethod
    def validate_email(cls, v):
        return _validate_email(v)


class VerifyOTPRequest(BaseModel):
    email: str
    code: str

    @field_validator('email')
    @classmethod
    def validate_email(cls, v):
        return _validate_email(v)

    @field_validator('code')
    @classmethod
    def validate_code(cls, v):
        v = v.strip()
        if not _OTP_REGEX.match(v):
            # Generic message — don't reveal expected format to attacker
            raise ValueError("Invalid input.")
        return v


class RegisterRequest(BaseModel):
    email: str
    password: str
    verification_token: str = Field(max_length=2000)  # from /auth/verify-otp

    @field_validator('email')
    @classmethod
    def validate_email(cls, v):
        return _validate_email(v)

    @field_validator('password')
    @classmethod
    def validate_password(cls, v):
        return _validate_password(v)


class LoginRequest(BaseModel):
    email: str
    password: str

    @field_validator('email')
    @classmethod
    def validate_email(cls, v):
        return _validate_email(v)

    # No password length check on login — user may have old shorter password
    # We just need it to be non-empty and not absurdly long
    @field_validator('password')
    @classmethod
    def validate_password(cls, v):
        if not v or len(v.encode()) > _PASSWORD_MAX_BYTES:
            raise ValueError("Invalid input.")
        return v


class ChatTurn(BaseModel):
    """An earlier message in the conversation, sent back as context."""
    role: Literal["user", "model"]
    text: str = Field(min_length=1, max_length=30_000)  # home.page.ts cuts longer answers


class ChatRequest(BaseModel):
    """Request model for the Gemini proxy /api/chat endpoint."""
    question: str = Field(min_length=1, max_length=2000)
    perspective: Literal[PERSPECTIVE_IDS] = "all"
    language: Literal[tuple(LANGUAGES)] = "English"
    history: list[ChatTurn] = Field(default=[], max_length=6)
    challenge: bool = False  # True when the user pressed "Challenge" on the last answer
    versus: list[Literal[tuple(PERSPECTIVES)]] = Field(default=[], max_length=2)  # two traditions to compare

    @field_validator('versus')
    @classmethod
    def validate_versus(cls, v):
        if v and len(set(v)) != 2:
            raise ValueError("Two different traditions are needed.")
        return v
