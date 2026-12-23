"""
Authentication routes — hardened for production.

SECURITY MEASURES:
- OTP generated with secrets (CSPRNG), hashed with SHA-256 before storage
- OTP compared with hmac.compare_digest (constant-time)
- OTP attempt tracking with lockout after 5 failures
- No account enumeration: all responses are generic
- JWT delivered via HttpOnly/Secure/SameSite cookies
- Rate limiting on all endpoints
- Generic error messages — never leak internal state
- Timing-safe password verification (dummy hash on user-not-found)
- An account can only be created with proof that its email address was verified
"""

import logging
import os
import secrets
import hashlib
import hmac
import time
from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from jose import JWTError, jwt
import bcrypt as _bcrypt_lib

from database import users_collection, otps_collection
from models import SendOTPRequest, VerifyOTPRequest, RegisterRequest, LoginRequest
from mailer import send_otp_email
from rate_limiter import (
    otp_send_limiter, otp_verify_limiter, login_limiter, register_limiter,
    OTP_SEND_EMAIL_WINDOW, OTP_SEND_EMAIL_MAX, OTP_SEND_IP_WINDOW, OTP_SEND_IP_MAX,
    OTP_VERIFY_WINDOW, OTP_VERIFY_MAX, LOGIN_WINDOW, LOGIN_MAX,
    REGISTER_WINDOW, REGISTER_MAX,
)

log = logging.getLogger("padho.auth")


def _require_database():
    """Sign-in needs a database. Without one, say so instead of crashing the whole app."""
    if users_collection is None or otps_collection is None:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Sign-in is not available right now.")


router = APIRouter(prefix="/auth", tags=["Authentication"], dependencies=[Depends(_require_database)])

ENVIRONMENT = os.getenv("ENVIRONMENT", "development")
JWT_SECRET = os.getenv("JWT_SECRET", "")
JWT_ALGORITHM = "HS256"

# SECURITY: Refuse to start with default/empty JWT secret
if not JWT_SECRET or JWT_SECRET == "padhoaurshikhoindia_secret_2025":
    if ENVIRONMENT == "production":
        raise RuntimeError(
            "FATAL: JWT_SECRET is not configured or still set to the default. "
            "Generate a random secret: python -c \"import secrets; print(secrets.token_hex(32))\""
        )
    else:
        # Allow default in dev, but warn loudly
        JWT_SECRET = "DEV_ONLY_insecure_jwt_secret_do_not_use_in_prod"
        print("[WARNING] Using insecure default JWT_SECRET. Set a real secret for production.")

# Dummy bcrypt hash used for timing-safe comparison when user doesn't exist
_DUMMY_HASH = _bcrypt_lib.hashpw(b"dummy_timing_pad", _bcrypt_lib.gensalt())


def _hash_password(password: str) -> str:
    """Hash a password with bcrypt."""
    return _bcrypt_lib.hashpw(password.encode('utf-8'), _bcrypt_lib.gensalt()).decode('utf-8')


def _verify_password(password: str, hashed: str) -> bool:
    """Verify a password against a bcrypt hash."""
    try:
        return _bcrypt_lib.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))
    except Exception:
        return False


def _get_client_ip(request: Request) -> str:
    """Extract client IP, respecting X-Forwarded-For if behind a reverse proxy."""
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def _hash_otp(otp_code: str) -> str:
    """Hash OTP with SHA-256. Suitable because OTPs are short-lived (5 min)."""
    return hashlib.sha256(otp_code.encode()).hexdigest()


def _verify_otp_hash(provided_code: str, stored_hash: str) -> bool:
    """Constant-time comparison of OTP hash."""
    provided_hash = _hash_otp(provided_code)
    return hmac.compare_digest(provided_hash, stored_hash)


def _create_access_token(data: dict, expires_delta: timedelta = timedelta(days=1)) -> str:
    """Create a signed JWT access token."""
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + expires_delta
    to_encode.update({"exp": int(expire.timestamp()), "iat": int(datetime.now(timezone.utc).timestamp())})
    return jwt.encode(to_encode, JWT_SECRET, algorithm=JWT_ALGORITHM)


def _read_token(token: str) -> dict:
    """Return the token's contents, or {} if it is invalid or expired."""
    try:
        return jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
    except JWTError:
        return {}


def _set_auth_cookie(response: Response, token: str):
    """Set JWT in a secure HttpOnly cookie."""
    is_prod = ENVIRONMENT == "production"
    response.set_cookie(
        key="padho_auth_token",
        value=token,
        httponly=True,
        secure=is_prod,               # Secure flag only in production (HTTPS)
        samesite="lax",
        max_age=86400,                 # 1 day
        path="/",
    )


def _clear_auth_cookie(response: Response):
    """Clear the auth cookie on logout."""
    response.delete_cookie(key="padho_auth_token", path="/")


# ── Send OTP ─────────────────────────────────────────────────────────────────

@router.post("/send-otp")
def send_otp(req: SendOTPRequest, request: Request):
    """
    Send a verification OTP to the given email.
    
    SECURITY:
    - Rate limited per email (3/15min) and per IP (10/15min)
    - Always returns same response regardless of whether email exists
    - OTP hashed before storage
    - OTP generated with CSPRNG
    """
    email = req.email
    client_ip = _get_client_ip(request)

    # Rate limit by email
    if not otp_send_limiter.is_allowed(f"email:{email}", OTP_SEND_EMAIL_WINDOW, OTP_SEND_EMAIL_MAX):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many requests. Please try again later."
        )

    # Rate limit by IP
    if not otp_send_limiter.is_allowed(f"ip:{client_ip}", OTP_SEND_IP_WINDOW, OTP_SEND_IP_MAX):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many requests. Please try again later."
        )

    # Generate 6-digit OTP with CSPRNG
    otp_code = f"{secrets.randbelow(900000) + 100000}"
    otp_hash = _hash_otp(otp_code)

    # Store hashed OTP with attempt counter
    otps_collection.update_one(
        {"email": email},
        {
            "$set": {
                "email": email,
                "code_hash": otp_hash,
                "attempts": 0,
                "created_at": datetime.now(timezone.utc)  # a real date, so MongoDB can expire it
            }
        },
        upsert=True
    )

    # Send email (may silently succeed even if email doesn't exist — that's intentional)
    try:
        send_otp_email(email, otp_code)
    except Exception as e:
        # SECURITY: Don't reveal to the client that sending failed, only log it
        log.error("Could not send the verification email: %s", e)

    # SECURITY: Always return the same response — never reveal if email exists
    return {"message": "If this email is valid, a verification code has been sent."}


# ── Verify OTP ───────────────────────────────────────────────────────────────

@router.post("/verify-otp")
def verify_otp(req: VerifyOTPRequest, request: Request):
    """
    Verify an OTP code.
    
    SECURITY:
    - Rate limited per email (5 attempts then lockout)
    - Constant-time hash comparison
    - OTP deleted after successful verification or max attempts
    - Generic error message for all failure cases
    - Returns a short-lived verification token (not is_new_user)
    """
    email = req.email
    code = req.code
    client_ip = _get_client_ip(request)

    # Rate limit verification attempts
    if not otp_verify_limiter.is_allowed(f"email:{email}", OTP_VERIFY_WINDOW, OTP_VERIFY_MAX):
        # Also delete the OTP to force re-request
        otps_collection.delete_one({"email": email})
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many verification attempts. Please request a new code."
        )

    # Generic error for all failure cases
    generic_error = HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail="Invalid verification credentials."
    )

    # Find OTP record
    otp_record = otps_collection.find_one({"email": email})
    if not otp_record:
        # Simulate processing time to prevent timing attack
        _hash_otp("000000")
        raise generic_error

    # Check if expired (5 minutes)
    created_at = otp_record.get("created_at")
    if created_at:
        if isinstance(created_at, str):
            try:
                s = created_at
                if s.endswith("Z"):
                    s = s[:-1] + "+00:00"
                if " " in s and "T" not in s:
                    s = s.replace(" ", "T")
                created_at = datetime.fromisoformat(s)
            except Exception:
                created_at = datetime.now(timezone.utc)
        elif hasattr(created_at, 'tzinfo') and created_at.tzinfo is None:
            created_at = created_at.replace(tzinfo=timezone.utc)

        time_diff = datetime.now(timezone.utc) - created_at
        if time_diff > timedelta(minutes=5):
            otps_collection.delete_one({"email": email})
            raise generic_error

    # Check attempt count
    attempts = otp_record.get("attempts", 0)
    if attempts >= 5:
        otps_collection.delete_one({"email": email})
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many verification attempts. Please request a new code."
        )

    # Verify OTP hash (constant-time comparison)
    stored_hash = otp_record.get("code_hash", "")
    if not _verify_otp_hash(code, stored_hash):
        # Increment attempt counter
        otps_collection.update_one(
            {"email": email},
            {"$inc": {"attempts": 1}}
        )
        raise generic_error

    # SUCCESS: Delete the used OTP (single-use)
    otps_collection.delete_one({"email": email})

    # Create a short-lived verification token (10 minutes)
    # This proves the user verified their email, used for register/login
    verification_token = _create_access_token(
        {"email": email, "purpose": "email_verified"},
        expires_delta=timedelta(minutes=10)
    )

    return {
        "message": "Verification successful.",
        "verification_token": verification_token
    }


# ── Register ─────────────────────────────────────────────────────────────────

@router.post("/register")
def register(req: RegisterRequest, request: Request, response: Response):
    """
    Register a new user.
    
    SECURITY:
    - Rate limited per IP (3/hour)
    - Needs the token from /verify-otp, for this same email address
    - Generic error message if user already exists (no enumeration)
    - Password hashed with bcrypt
    - JWT set in HttpOnly cookie
    """
    email = req.email
    password = req.password
    client_ip = _get_client_ip(request)

    # Rate limit by IP
    if not register_limiter.is_allowed(f"ip:{client_ip}", REGISTER_WINDOW, REGISTER_MAX):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many requests. Please try again later."
        )

    # The email address must have been verified in the last 10 minutes
    claims = _read_token(req.verification_token)
    if claims.get("purpose") != "email_verified" or claims.get("email") != email:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Please verify your email again."
        )

    # Check if user already exists — return GENERIC error
    if users_collection.find_one({"email": email}):
        # SECURITY: Same error message whether user exists or other failure
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unable to complete registration. Please try logging in instead."
        )

    # Hash password with bcrypt
    hashed_password = _hash_password(password)

    # Create user
    new_user = {
        "email": email,
        "password": hashed_password,
        "created_at": datetime.now(timezone.utc).isoformat()
    }

    try:
        users_collection.insert_one(new_user)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred."
        )

    # Generate token and set HttpOnly cookie
    token = _create_access_token({"email": email})
    _set_auth_cookie(response, token)

    return {
        "message": "Registration successful.",
        "user": {"email": email}
    }


# ── Login ────────────────────────────────────────────────────────────────────

@router.post("/login")
def login(req: LoginRequest, request: Request, response: Response):
    """
    Authenticate user with email and password.
    
    SECURITY:
    - Rate limited per email (5/15min)
    - Timing-safe: always runs bcrypt.verify even if user doesn't exist
    - Generic error message for all failure cases
    - JWT set in HttpOnly cookie
    """
    email = req.email
    password = req.password
    client_ip = _get_client_ip(request)

    # Rate limit by email
    if not login_limiter.is_allowed(f"email:{email}", LOGIN_WINDOW, LOGIN_MAX):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many login attempts. Please try again later."
        )

    # Rate limit by IP (wider limit)
    if not login_limiter.is_allowed(f"ip:{client_ip}", LOGIN_WINDOW, LOGIN_MAX * 3):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many login attempts. Please try again later."
        )

    generic_error = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid email or password."
    )

    # Find user
    user = users_collection.find_one({"email": email})

    if not user:
        # SECURITY: Run bcrypt.checkpw against dummy hash to prevent timing attack
        # An attacker cannot distinguish "user not found" from "wrong password" by response time
        _bcrypt_lib.checkpw(password.encode('utf-8'), _DUMMY_HASH)
        raise generic_error

    # Verify password
    if not _verify_password(password, user["password"]):
        raise generic_error

    # Generate token and set HttpOnly cookie
    token = _create_access_token({"email": email})
    _set_auth_cookie(response, token)

    return {
        "message": "Login successful.",
        "user": {"email": email}
    }


# ── Logout ───────────────────────────────────────────────────────────────────

@router.post("/logout")
def logout(response: Response):
    """Clear the authentication cookie."""
    _clear_auth_cookie(response)
    return {"message": "Logged out successfully."}


# ── Session check ────────────────────────────────────────────────────────────

@router.get("/me")
def get_current_user(request: Request):
    """
    Return the currently authenticated user from the JWT cookie.
    Used by the frontend to check if the user is logged in.
    """
    claims = _read_token(request.cookies.get("padho_auth_token", ""))

    # A token with a purpose only proves an email was verified; it is not a login
    if not claims.get("email") or "purpose" in claims:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated."
        )
    return {"user": {"email": claims["email"]}}
