from unittest.mock import patch

from django.core.cache import cache
from django.test import override_settings

from identity.throttling import auth_attempt_allowed


@override_settings(
    AUTH_RATE_LIMIT_REQUIRE_SHARED_CACHE=False,
    AUTH_RATE_LIMIT_FAIL_OPEN=False,
)
def test_auth_throttle_uses_hashed_keys_and_enforces_limit():
    cache.clear()
    with patch("identity.throttling.cache.add", wraps=cache.add) as cache_add:
        assert auth_attempt_allowed("register", "192.0.2.10", "person@example.test", 2)
        key = cache_add.call_args.args[0]
        assert "192.0.2.10" not in key
        assert "person@example.test" not in key
        assert auth_attempt_allowed("register", "192.0.2.10", "person@example.test", 2)
        assert not auth_attempt_allowed("register", "192.0.2.10", "person@example.test", 2)
    cache.clear()


@override_settings(
    AUTH_RATE_LIMIT_REQUIRE_SHARED_CACHE=False,
    AUTH_RATE_LIMIT_FAIL_OPEN=False,
)
def test_auth_throttle_limits_ip_and_email_independently():
    cache.clear()
    assert auth_attempt_allowed("login", "192.0.2.11", "first@example.test", 2)
    assert auth_attempt_allowed("login", "192.0.2.11", "second@example.test", 2)
    assert not auth_attempt_allowed("login", "192.0.2.11", "third@example.test", 2)

    cache.clear()
    assert auth_attempt_allowed("login", "192.0.2.12", "same@example.test", 2)
    assert auth_attempt_allowed("login", "192.0.2.13", "same@example.test", 2)
    assert not auth_attempt_allowed("login", "192.0.2.14", "same@example.test", 2)
    cache.clear()
