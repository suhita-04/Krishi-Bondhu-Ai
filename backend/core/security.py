"""Password hashing, session tokens, phone normalisation and a small rate limiter."""

from __future__ import annotations

import base64
import hashlib
import hmac
import re
import secrets
import threading
import time
from collections import defaultdict, deque
from datetime import datetime, timedelta, timezone
from typing import Deque, Dict, Optional

import jwt

from .config import settings

# ---------------------------------------------------------------------------
# Password hashing – scrypt (memory-hard, stdlib) with per-user random salt.
# Format: scrypt$<n>$<r>$<p>$<salt_b64>$<hash_b64>
# ---------------------------------------------------------------------------
_SCRYPT_N, _SCRYPT_R, _SCRYPT_P, _DKLEN = 2 ** 14, 8, 1, 32


def _b64(data: bytes) -> str:
    return base64.b64encode(data).decode("ascii")


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(
        password.encode("utf-8"), salt=salt, n=_SCRYPT_N, r=_SCRYPT_R, p=_SCRYPT_P, dklen=_DKLEN
    )
    return f"scrypt${_SCRYPT_N}${_SCRYPT_R}${_SCRYPT_P}${_b64(salt)}${_b64(digest)}"


def verify_password(password: str, stored: str) -> bool:
    try:
        algo, n, r, p, salt_b64, hash_b64 = stored.split("$")
        if algo != "scrypt":
            return False
        expected = base64.b64decode(hash_b64)
        digest = hashlib.scrypt(
            password.encode("utf-8"),
            salt=base64.b64decode(salt_b64),
            n=int(n), r=int(r), p=int(p), dklen=len(expected),
        )
        return hmac.compare_digest(digest, expected)
    except (ValueError, TypeError):
        return False


# A dummy hash so that "unknown phone" and "wrong password" take the same time.
DUMMY_HASH = hash_password(secrets.token_urlsafe(12))

_COMMON_PASSWORDS = {
    "123456", "1234567", "12345678", "123456789", "1234567890", "111111", "000000",
    "654321", "123123", "password", "qwerty", "abc123", "112233", "121212", "666666",
    "888888", "999999", "bangladesh",
}


def password_problem(password: str) -> Optional[str]:
    """Return an error code if the password is too weak, else None."""
    if len(password) < 6:
        return "password_too_short"
    if len(password) > 128:
        return "password_too_long"
    if password.lower() in _COMMON_PASSWORDS or len(set(password)) == 1:
        return "password_too_common"
    return None


# ---------------------------------------------------------------------------
# Bangladeshi mobile number normalisation (accepts Bangla digits, +880, spaces)
# ---------------------------------------------------------------------------
_BN_DIGITS = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")
_BD_MOBILE = re.compile(r"^01[3-9]\d{8}$")


def normalize_phone(raw: str) -> Optional[str]:
    if not raw:
        return None
    digits = re.sub(r"\D", "", raw.translate(_BN_DIGITS))
    if digits.startswith("880"):
        digits = digits[2:]
    elif digits.startswith("88") and len(digits) == 13:
        digits = digits[2:]
    return digits if _BD_MOBILE.match(digits) else None


def mask_phone(phone: str) -> str:
    return f"{phone[:3]}****{phone[-4:]}" if len(phone) == 11 else phone


# ---------------------------------------------------------------------------
# Session tokens (JWT, HS256) – delivered only in an httpOnly cookie.
# ---------------------------------------------------------------------------
_ALGO = "HS256"
_ISSUER = "krishi-bondhu-ai"


def create_session_token(user_id: int, token_version: int) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "tv": token_version,
        "iat": now,
        "exp": now + timedelta(days=settings.session_days),
        "iss": _ISSUER,
        "jti": secrets.token_hex(8),
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=_ALGO)


def decode_session_token(token: str) -> Optional[dict]:
    try:
        return jwt.decode(
            token, settings.jwt_secret, algorithms=[_ALGO], issuer=_ISSUER,
            options={"require": ["sub", "exp", "iat", "iss"]},
        )
    except jwt.PyJWTError:
        return None


# ---------------------------------------------------------------------------
# In-memory sliding-window rate limiter (per process; good enough for 1 dyno).
# ---------------------------------------------------------------------------
class RateLimiter:
    def __init__(self, max_events: int, window_s: float):
        self.max_events = max_events
        self.window_s = window_s
        self._events: Dict[str, Deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def _prune(self, key: str, now: float) -> Deque[float]:
        q = self._events[key]
        while q and now - q[0] > self.window_s:
            q.popleft()
        return q

    def is_blocked(self, key: str) -> bool:
        with self._lock:
            return len(self._prune(key, time.monotonic())) >= self.max_events

    def hit(self, key: str) -> None:
        with self._lock:
            now = time.monotonic()
            self._prune(key, now).append(now)
            if len(self._events) > 50_000:  # memory guard
                self._events.clear()

    def reset(self, key: str) -> None:
        with self._lock:
            self._events.pop(key, None)


login_failures = RateLimiter(max_events=5, window_s=15 * 60)          # per IP + phone
phone_failures = RateLimiter(max_events=20, window_s=60 * 60)         # per phone, any IP
signup_attempts = RateLimiter(max_events=10, window_s=60 * 60)
