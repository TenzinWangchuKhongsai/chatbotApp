"""
In-memory sliding-window rate limiter.

Tracks request counts per key (IP, email, etc.) within configurable windows.
No external dependencies — suitable for single-instance deployments.
For multi-instance, replace with Redis-backed limiter.
"""

import time
from collections import defaultdict
from threading import Lock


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


# ── Singleton instances ──────────────────────────────────────────────────────
# Each limiter tracks a different concern so limits don't interfere.

otp_send_limiter = RateLimiter()       # OTP send requests
otp_verify_limiter = RateLimiter()     # OTP verification attempts
login_limiter = RateLimiter()          # Login attempts
register_limiter = RateLimiter()       # Registration attempts
chat_limiter = RateLimiter()           # Gemini proxy requests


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

# Chat (Gemini proxy): max 20 per IP per minute
CHAT_WINDOW = 60
CHAT_MAX = 20
