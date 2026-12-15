from datetime import timedelta

import pytest

from identity.models import AuthToken, AuthTokenPurpose, User, normalize_email_address


@pytest.mark.django_db
def test_email_normalisation_lowercases_and_trims():
    assert normalize_email_address("  User@Example.COM ") == "user@example.com"


@pytest.mark.django_db
def test_user_manager_normalizes_email_and_hashes_password():
    user = User.objects.create_user("Mixed@Example.com", "AgriFlow-Test-42!")
    assert user.email == "mixed@example.com"
    assert user.password != "AgriFlow-Test-42!"
    assert user.is_verified is False


@pytest.mark.django_db
def test_token_stores_hash_only_and_is_single_use(make_user):
    user = make_user()
    token, raw = AuthToken.create_for_user(
        user, AuthTokenPurpose.PASSWORD_RESET, timedelta(hours=1)
    )
    assert token.token_hash != raw
    assert AuthToken.consume(raw, AuthTokenPurpose.PASSWORD_RESET) is not None
    assert AuthToken.consume(raw, AuthTokenPurpose.PASSWORD_RESET) is None


@pytest.mark.django_db
def test_token_expiry_rejects(make_user):
    user = make_user()
    token, raw = AuthToken.create_for_user(
        user, AuthTokenPurpose.EMAIL_VERIFICATION, timedelta(hours=-1)
    )
    assert AuthToken.consume(raw, AuthTokenPurpose.EMAIL_VERIFICATION) is None
