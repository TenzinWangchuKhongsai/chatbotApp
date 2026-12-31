"""
Rate limits.

- RateLimiter: sliding windows of minutes, in the memory of one server. Stops bursts.
- used_today: counts per day. With MONGO_URI all servers share the count, otherwise each has its own.
"""

import hashlib
import ipaddress
import os
import time
from collections import defaultdict
from datetime import datetime, timezone
from threading import Lock

from fastapi import Request
from pymongo import ReturnDocument
from pymongo.errors import PyMongoError

import database


class _RateBucket:
    """Tracks timestamps of requests within a sliding window."""

    __slots__ = ("timestamps", "lock")

    def __init__(self):
        self.timestamps: list[float] = []
        self.lock = Lock()

    def hit(self, window_seconds: float, max_hits: int) -> bool:
        """Record a request. Returns True if allowed, False if rate-limited."""
        now = time.monotonic()
        cutoff = now - window_seconds

        with self.lock:
            # Prune expired entries
            self.timestamps = [t for t in self.timestamps if t > cutoff]

            if len(self.timestamps) >= max_hits:
                return False  # Rate limited

            self.timestamps.append(now)
            return True  # Allowed

    def count(self, window_seconds: float) -> int:
        """Return number of requests in the current window."""
        now = time.monotonic()
        cutoff = now - window_seconds
        with self.lock:
            self.timestamps = [t for t in self.timestamps if t > cutoff]
            return len(self.timestamps)


class RateLimiter:
    """Sliding-window rate limiter with per-key tracking."""

    def __init__(self):
        self._buckets: dict[str, _RateBucket] = defaultdict(_RateBucket)
        self._global_lock = Lock()

    def _get_bucket(self, key: str) -> _RateBucket:
        if len(self._buckets) > 10_000:
            self.cleanup()
        with self._global_lock:
            return self._buckets[key]

    def is_allowed(self, key: str, window_seconds: float, max_hits: int) -> bool:
        """Check if request is allowed and record it if so."""
        bucket = self._get_bucket(key)
        return bucket.hit(window_seconds, max_hits)

    def get_count(self, key: str, window_seconds: float) -> int:
        """Get current request count without recording a new hit."""
        bucket = self._get_bucket(key)
        return bucket.count(window_seconds)

    def cleanup(self, max_age_seconds: float = 3600):
        """Remove keys with no recent activity to prevent memory leaks."""
        now = time.monotonic()
        with self._global_lock:
            stale_keys = []
            for key, bucket in self._buckets.items():
                with bucket.lock:
                    bucket.timestamps = [t for t in bucket.timestamps if t > now - max_age_seconds]
                    if not bucket.timestamps:
                        stale_keys.append(key)
            for key in stale_keys:
                del self._buckets[key]


# ── Who is asking, and how much was asked today ──────────────────────────────

def client_ip(request: Request) -> str:
    """
    The address of the caller. Anyone can write an X-Forwarded-For header, so it only counts on Vercel,
    which replaces it. An IPv6 user owns a whole /64 network, so that counts as one address.
    """
    ip = request.client.host if request.client else "unknown"
    if os.getenv("VERCEL"):
        ip = request.headers.get("x-forwarded-for", ip).split(",")[0].strip()
    try:
        address = ipaddress.ip_address(ip)
    except ValueError:
        return ip
    return str(ipaddress.ip_network(f"{ip}/64", strict=False)) if address.version == 6 else ip


_today: dict[str, int] = {}


def used_today(who: str) -> int:
    """Counts one more use and returns how many there were today. Addresses are only kept as a hash."""
    now = datetime.now(timezone.utc)
    secret = os.getenv("JWT_SECRET", "")
    key = f"{now:%Y-%m-%d}:{hashlib.sha256(f'{secret}{now:%Y-%m-%d}{who}'.encode()).hexdigest()}"
    if database.counters_collection is not None:
        try:
            return database.counters_collection.find_one_and_update(
                {"_id": key}, {"$inc": {"count": 1}, "$setOnInsert": {"created_at": now}},
                upsert=True, return_document=ReturnDocument.AFTER,
            )["count"]
        except PyMongoError:
            pass  # count in memory instead
    if _today and not next(iter(_today)).startswith(f"{now:%Y-%m-%d}"):
        _today.clear()
    _today[key] = _today.get(key, 0) + 1
    return _today[key]


# ── Singleton instances ──────────────────────────────────────────────────────
# Each limiter tracks a different concern so limits don't interfere.

otp_send_limiter = RateLimiter()       # OTP send requests
otp_verify_limiter = RateLimiter()     # OTP verification attempts
login_limiter = RateLimiter()          # Login attempts
register_limiter = RateLimiter()       # Registration attempts
chat_limiter = RateLimiter()           # Gemini proxy requests
read_limiter = RateLimiter()           # Verses around a verse
report_limiter = RateLimiter()         # Reports of mistakes


# ── Limit constants ──────────────────────────────────────────────────────────

# OTP sending: max 3 per email per 15 min, max 10 per IP per 15 min
OTP_SEND_EMAIL_WINDOW = 900      # 15 minutes
OTP_SEND_EMAIL_MAX = 3
OTP_SEND_IP_WINDOW = 900
OTP_SEND_IP_MAX = 10

# OTP verification: max 5 attempts per email before lockout
OTP_VERIFY_WINDOW = 900          # 15 minutes
OTP_VERIFY_MAX = 5

# Login: max 5 per email per 15 min
LOGIN_WINDOW = 900
LOGIN_MAX = 5

# Registration: max 3 per IP per hour
REGISTER_WINDOW = 3600
REGISTER_MAX = 3

# Chat: max 12 per IP per minute, and per day 200 per IP and DAILY_QUESTIONS in all. Mobile networks
# in India put many people behind one address, so the limit per address can't be much lower.
CHAT_WINDOW = 60
CHAT_MAX = 12
CHAT_DAY_MAX = 200
CHAT_DAY_TOTAL = int(os.getenv("DAILY_QUESTIONS") or 2000)

READ_WINDOW = 60
READ_MAX = 120

REPORT_WINDOW = 3600
REPORT_MAX = 10
