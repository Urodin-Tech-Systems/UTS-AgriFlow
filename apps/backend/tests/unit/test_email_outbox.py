from datetime import timedelta
from unittest.mock import Mock, patch

import pytest
from django.utils import timezone

from identity.email import deliver_email_now
from identity.models import EmailOutbox


@pytest.mark.django_db
def test_email_outbox_delivery_is_fenced_and_scrubs_message_body():
    message = EmailOutbox.objects.create(
        category="verification",
        recipient_email="person@example.test",
        subject="Verify",
        text_body="sensitive-one-time-token",
        html_body="<p>sensitive-one-time-token</p>",
    )
    provider = Mock()
    provider.send.return_value = "provider-message-123"

    with patch("identity.providers.get_email_provider", return_value=provider):
        assert deliver_email_now(str(message.pk)) == "sent"
        assert deliver_email_now(str(message.pk)) == "skipped"

    message.refresh_from_db()
    assert message.status == EmailOutbox.Status.SENT
    assert message.provider_message_id == "provider-message-123"
    assert message.sent_at is not None
    assert message.text_body == ""
    assert message.html_body == ""
    assert message.claim_token is None
    assert message.lease_expires_at is None
    provider.send.assert_called_once()


@pytest.mark.django_db
def test_email_outbox_failure_persists_safe_error_and_retry_time():
    message = EmailOutbox.objects.create(
        category="password_reset",
        recipient_email="person@example.test",
        subject="Reset",
        text_body="sensitive-reset-token",
    )
    provider = Mock()
    provider.send.side_effect = RuntimeError("private provider response and secret")

    with patch("identity.providers.get_email_provider", return_value=provider):
        with pytest.raises(RuntimeError):
            deliver_email_now(str(message.pk))

    message.refresh_from_db()
    assert message.status == EmailOutbox.Status.FAILED
    assert message.last_error == "RuntimeError"
    assert "secret" not in message.last_error
    assert message.next_attempt_at > timezone.now()
    assert message.text_body == "sensitive-reset-token"
    assert message.claim_token is None
    assert message.lease_expires_at is None


@pytest.mark.django_db
def test_email_outbox_respects_retry_deadline():
    message = EmailOutbox.objects.create(
        category="verification",
        recipient_email="person@example.test",
        subject="Verify",
        text_body="retry later",
        status=EmailOutbox.Status.FAILED,
        attempts=1,
        next_attempt_at=timezone.now() + timedelta(minutes=5),
    )
    provider = Mock()
    with patch("identity.providers.get_email_provider", return_value=provider):
        assert deliver_email_now(str(message.pk)) == "deferred"
    provider.send.assert_not_called()


def test_provider_authentication_headers_follow_provider_contract(settings):
    from identity.providers import BrevoProvider, ResendProvider

    class FakeResponse:
        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

        def read(self):
            return b'{"messageId":"msg-1","id":"msg-2"}'

    settings.DEFAULT_FROM_EMAIL = "AgriFlow <sender@example.test>"
    settings.BREVO_API_KEY = "brevo-secret"
    settings.RESEND_API_KEY = "resend-secret"

    with patch("identity.providers.urllib.request.urlopen", return_value=FakeResponse()) as send:
        BrevoProvider().send(recipient="person@example.test", subject="Subject", text_body="Body")
        brevo_request = send.call_args.args[0]
        brevo_headers = {key.lower(): value for key, value in brevo_request.header_items()}
        assert brevo_headers["api-key"] == "brevo-secret"
        assert "authorization" not in brevo_headers

        ResendProvider().send(recipient="person@example.test", subject="Subject", text_body="Body")
        resend_request = send.call_args.args[0]
        resend_headers = {key.lower(): value for key, value in resend_request.header_items()}
        assert resend_headers["authorization"] == "Bearer resend-secret"
