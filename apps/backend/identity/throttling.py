"""Shared, privacy-preserving throttling for public authentication actions."""

from __future__ import annotations

import hashlib
import hmac
import logging

from django.conf import settings
from django.core.cache import cache

logger = logging.getLogger(__name__)
WINDOW_SECONDS = 900


def _digest(value: str) -> str:
    secret = str(settings.SECRET_KEY).encode("utf-8")
    return hmac.new(
        secret, (value or "").strip().lower().encode("utf-8"), hashlib.sha256
    ).hexdigest()[:32]


def auth_attempt_allowed(action: str, ip: str, email: str, limit: int) -> bool:
    """Return False after limit; raw email/IP values never enter cache keys.

    Production fails closed when shared rate-limit storage is unavailable.
    Local DEBUG development may fail open to keep an unconfigured workstation usable.
    """
    if (
        settings.AUTH_RATE_LIMIT_REQUIRE_SHARED_CACHE
        and "redis" not in settings.CACHES["default"]["BACKEND"].lower()
    ):
        return False
    keys = (
        f"auth-throttle:v2:{_digest(action)}:ip:{_digest(ip)}",
        f"auth-throttle:v2:{_digest(action)}:email:{_digest(email)}",
    )
    try:
        allowed = True
        for key in keys:
            if cache.add(key, 1, timeout=WINDOW_SECONDS):
                continue
            allowed = cache.incr(key) <= max(1, int(limit)) and allowed
        return allowed
    except Exception:
        logger.exception("Authentication rate-limit cache unavailable")
        return bool(getattr(settings, "AUTH_RATE_LIMIT_FAIL_OPEN", settings.DEBUG))
