import re
from pydantic import BaseModel, field_validator, model_validator


# ── Constants ────────────────────────────────────────────────────────────────
_EMAIL_REGEX = re.compile(
    r"^[a-zA-Z0-9][a-zA-Z0-9._%+\-]*@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}$"
)
_EMAIL_MAX_LEN = 254           # RFC 5321
_PASSWORD_MIN_LEN = 12
_PASSWORD_MAX_LEN = 128        # Prevent bcrypt/hash DoS with huge payloads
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
    if len(v) > _PASSWORD_MAX_LEN:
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
        if not v or len(v) > _PASSWORD_MAX_LEN:
            raise ValueError("Invalid input.")
        return v


class ChatRequest(BaseModel):
    """Request model for the Gemini proxy /api/chat endpoint."""
    question: str
    language: str = "English"

    @field_validator('question')
    @classmethod
    def validate_question(cls, v):
        v = v.strip()
        if not v or len(v) > 500:
            raise ValueError("Question must be between 1 and 500 characters.")
        return v

    @field_validator('language')
    @classmethod
    def validate_language(cls, v):
        v = v.strip()
        allowed = {
            'English', 'Hindi', 'Bengali', 'Telugu', 'Marathi', 'Tamil',
            'Gujarati', 'Urdu', 'Kannada', 'Odia', 'Malayalam', 'Punjabi',
            'Assamese', 'Maithili', 'Sanskrit', 'Nepali', 'Sindhi', 'Dogri',
            'Manipuri', 'Bodo', 'Konkani', 'Kashmiri', 'Santali', 'Mizo', 'Tulu'
        }
        if v not in allowed:
            raise ValueError("Unsupported language.")
        return v


class CounterChatRequest(BaseModel):
    """Request model for the Gemini proxy /api/chat/counter endpoint."""
    religion_name: str
    original_question: str
    original_answer: str
    counter_question: str

    @field_validator('religion_name')
    @classmethod
    def validate_religion(cls, v):
        v = v.strip()
        allowed = {
            'Islam', 'Hinduism', 'Christianity', 'Buddhism',
            'Judaism', 'Sikhism', 'Zoroastrianism', 'Jainism', 'Science'
        }
        if v not in allowed:
            raise ValueError("Invalid religion.")
        return v

    @field_validator('original_question', 'original_answer', 'counter_question')
    @classmethod
    def validate_text_fields(cls, v):
        v = v.strip()
        if not v or len(v) > 2000:
            raise ValueError("Text field must be between 1 and 2000 characters.")
        return v
