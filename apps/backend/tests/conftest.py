import pytest
from django.core.cache import cache
from rest_framework.test import APIClient

STRONG_PASSWORD = "AgriFlow-Test-42!"


@pytest.fixture(autouse=True)
def _isolate_email_delivery(settings):
    # Never let a developer's .env provider credentials trigger real network
    # delivery from the test suite. Provider-specific behaviour is mocked in
    # the dedicated unit tests.
    from django.core import mail

    settings.EMAIL_PROVIDER = "django"
    settings.EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
    mail.outbox = []
    yield


@pytest.fixture(autouse=True)
def _clear_cache():
    cache.clear()
    yield
    cache.clear()


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def make_user(db):
    from django.utils import timezone

    from identity.models import User

    counter = {"n": 0}

    def _make(email=None, password=STRONG_PASSWORD, verified=True, full_name="Synthetic User"):
        counter["n"] += 1
        user = User.objects.create_user(
            email=email or f"user{counter['n']}@example.test",
            password=password,
            full_name=full_name,
        )
        if verified:
            user.email_verified_at = timezone.now()
            user.save(update_fields=["email_verified_at", "updated_at"])
        return user

    return _make


def extract_token_from_outbox(index=0):
    """Registration/verification/reset emails carry the raw token on its own line."""
    from django.core import mail

    body = mail.outbox[index].body
    for line in body.splitlines():
        token = line.strip()
        if len(token) >= 40 and " " not in token:
            return token
    raise AssertionError(f"No token line found in email body:\n{body}")
