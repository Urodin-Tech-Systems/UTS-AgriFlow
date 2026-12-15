"""Lightweight per-(action, IP, email) cache throttle for auth endpoints.

Limitation (Phase 1): uses Django's default cache (locmem in dev), so
counters are per-process. Production must configure a shared cache.
"""

from django.core.cache import cache

WINDOW_SECONDS = 900


def auth_attempt_allowed(action: str, ip: str, email: str, limit: int) -> bool:
    key = f"auth-throttle:{action}:{ip}:{email.lower()}"
    try:
        count = cache.incr(key)
    except ValueError:
        cache.set(key, 1, timeout=WINDOW_SECONDS)
        return True
    if count == 1:
        cache.expire(key, WINDOW_SECONDS)
    return count <= limit
