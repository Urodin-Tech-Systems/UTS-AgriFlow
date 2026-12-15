from django.conf import settings
from django.contrib.sessions.models import Session
from django.core.mail import send_mail
from django.db import transaction
from django.utils import timezone

from identity.models import (
    EMAIL_VERIFICATION_TTL,
    PASSWORD_RESET_TTL,
    AuthToken,
    AuthTokenPurpose,
)


def _send(user, purpose, ttl, subject, body_template):
    _token, raw = AuthToken.create_for_user(user, purpose, ttl)
    body = body_template.format(token=raw, front_base=settings.FRONTEND_BASE_URL)
    send_mail(subject, body, settings.DEFAULT_FROM_EMAIL, [user.email], fail_silently=True)
    return raw


def send_verification_email(user):
    return _send(
        user,
        AuthTokenPurpose.EMAIL_VERIFICATION,
        EMAIL_VERIFICATION_TTL,
        "Verify your AgriFlow email",
        "Verify your AgriFlow account email using this token (valid 24 hours):\n\n"
        "{token}\n\nIf you did not create this account, ignore this message.\n{front_base}",
    )


def send_password_reset_email(user):
    return _send(
        user,
        AuthTokenPurpose.PASSWORD_RESET,
        PASSWORD_RESET_TTL,
        "Reset your AgriFlow password",
        "Reset your AgriFlow password using this token (valid 1 hour):\n\n"
        "{token}\n\nIf you did not request this, ignore this message.\n{front_base}",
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
