"""Identity email orchestration backed by the durable email outbox."""

from urllib.parse import urlencode

from django.conf import settings
from django.contrib.sessions.models import Session
from django.db import transaction
from django.utils import timezone

from identity.email import enqueue_email
from identity.email_templates import transactional_message
from identity.models import (
    EMAIL_VERIFICATION_TTL,
    PASSWORD_RESET_TTL,
    AuthToken,
    AuthTokenPurpose,
)


def _send(user, purpose, ttl, subject, heading, intro, path, action_label, expiry, next_path=None):
    token, raw = AuthToken.create_for_user(user, purpose, ttl)
    query = {"token": raw}
    if next_path:
        query["next"] = next_path
    action_url = f"{settings.FRONTEND_BASE_URL.rstrip('/')}{path}?{urlencode(query)}"
    text, html = transactional_message(
        heading=heading,
        intro=intro,
        action_url=action_url,
        action_label=action_label,
        expiry=expiry,
        footer="If you did not request this message, you can safely ignore it.",
    )
    enqueue_email(
        recipient=user.email,
        subject=subject,
        text_body=f"{text}\n\n{raw}",
        html_body=html,
        category=purpose,
        dedupe_key=f"identity:{token.pk}",
    )
    return raw


def send_verification_email(user, next_path=None):
    return _send(
        user,
        AuthTokenPurpose.EMAIL_VERIFICATION,
        EMAIL_VERIFICATION_TTL,
        "Verify your AgriFlow email",
        "Verify your email address",
        "Complete your AgriFlow account setup by confirming this email address.",
        "/verify-email",
        "Verify email",
        "This verification link expires in 24 hours.",
        next_path=next_path,
    )


def send_password_reset_email(user):
    return _send(
        user,
        AuthTokenPurpose.PASSWORD_RESET,
        PASSWORD_RESET_TTL,
        "Reset your AgriFlow password",
        "Reset your password",
        "Use the secure link below to choose a new AgriFlow password.",
        "/reset-password",
        "Reset password",
        "This password reset link expires in 1 hour.",
    )


def invalidate_user_tokens(user, purpose=None):
    qs = AuthToken.objects.filter(user=user, consumed_at__isnull=True)
    if purpose:
        qs = qs.filter(purpose=purpose)
    qs.update(consumed_at=timezone.now())


@transaction.atomic
def flush_user_sessions(user, keep_session_key=None):
    for session in Session.objects.all():
        data = session.get_decoded()
        if data.get("_auth_user_id") == str(user.pk) and session.session_key != keep_session_key:
            session.delete()
