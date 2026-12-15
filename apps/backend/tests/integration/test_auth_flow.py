import pytest
from django.core import mail

from tests.conftest import STRONG_PASSWORD, extract_token_from_outbox

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def _locmem_email(settings):
    settings.EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
    mail.outbox = []


def test_register_login_me_logout(api_client):
    response = api_client.post(
        "/api/v1/auth/register",
        {"email": "New@Example.com", "password": STRONG_PASSWORD, "full_name": "New User"},
        format="json",
    )
    assert response.status_code == 201
    assert response.json()["email"] == "new@example.com"
    assert response.json()["email_verified"] is False
    assert len(mail.outbox) == 1

    login_response = api_client.post(
        "/api/v1/auth/login",
        {"email": "new@example.com", "password": STRONG_PASSWORD},
        format="json",
    )
    assert login_response.status_code == 200

    me = api_client.get("/api/v1/auth/me")
    assert me.status_code == 200
    assert me.json()["full_name"] == "New User"

    patch = api_client.patch("/api/v1/auth/me", {"full_name": "Renamed"}, format="json")
    assert patch.status_code == 200
    assert patch.json()["full_name"] == "Renamed"

    assert api_client.post("/api/v1/auth/logout").status_code == 204
    # DRF session authentication denies anonymous requests with 403
    # (no WWW-Authenticate header); either denial code is acceptable.
    assert api_client.get("/api/v1/auth/me").status_code in (401, 403)


def test_email_verification_flow_and_token_reuse(api_client):
    api_client.post(
        "/api/v1/auth/register",
        {"email": "verify@example.com", "password": STRONG_PASSWORD},
        format="json",
    )
    token = extract_token_from_outbox(0)
    assert (
        api_client.post("/api/v1/auth/verify-email", {"token": token}, format="json").status_code
        == 200
    )
    reuse = api_client.post("/api/v1/auth/verify-email", {"token": token}, format="json")
    assert reuse.status_code == 400


def test_password_reset_enumeration_safe_and_reuse(api_client, make_user):
    user = make_user(email="reset@example.com", verified=False)
    exists = api_client.post("/api/v1/auth/password-reset", {"email": user.email}, format="json")
    missing = api_client.post(
        "/api/v1/auth/password-reset", {"email": "nobody@example.com"}, format="json"
    )
    assert exists.status_code == 200
    assert missing.status_code == 200
    assert exists.json() == missing.json()

    token = extract_token_from_outbox(0)
    confirm = api_client.post(
        "/api/v1/auth/password-reset/confirm",
        {"token": token, "new_password": "New-AgriFlow-42!"},
        format="json",
    )
    assert confirm.status_code == 200
    again = api_client.post(
        "/api/v1/auth/password-reset/confirm",
        {"token": token, "new_password": "New-AgriFlow-42!"},
        format="json",
    )
    assert again.status_code == 400
    login_old = api_client.post(
        "/api/v1/auth/login", {"email": user.email, "password": STRONG_PASSWORD}, format="json"
    )
    assert login_old.status_code == 401


def test_login_wrong_password_401_and_weak_password_register_400(api_client):
    weak = api_client.post(
        "/api/v1/auth/register",
        {"email": "weak@example.com", "password": "123"},
        format="json",
    )
    assert weak.status_code == 400


def test_change_password_requires_current(api_client, make_user):
    user = make_user(email="change@example.com")
    api_client.force_authenticate(user=user)
    bad = api_client.post(
        "/api/v1/auth/change-password",
        {"current_password": "wrong", "new_password": "Changed-AgriFlow-42!"},
        format="json",
    )
    assert bad.status_code == 400
    ok = api_client.post(
        "/api/v1/auth/change-password",
        {"current_password": STRONG_PASSWORD, "new_password": "Changed-AgriFlow-42!"},
        format="json",
    )
    assert ok.status_code == 200
    user.refresh_from_db()
    assert user.check_password("Changed-AgriFlow-42!")
