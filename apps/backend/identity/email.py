"""Durable transactional email enqueueing and delivery orchestration."""

from __future__ import annotations

import logging

from django.conf import settings
from django.db import transaction

from identity.models import EmailOutbox

logger = logging.getLogger(__name__)


def enqueue_email(*, recipient, subject, text_body, category, html_body=None, dedupe_key=None):
    """Persist before dispatch; a broker outage never loses the message."""
    message, created = (
        EmailOutbox.objects.get_or_create(
            dedupe_key=dedupe_key,
            defaults={
                "recipient_email": recipient.strip().lower(),
                "subject": subject,
                "text_body": text_body,
                "html_body": html_body or "",
                "category": category,
            },
        )
        if dedupe_key
        else (
            EmailOutbox.objects.create(
                recipient_email=recipient.strip().lower(),
                subject=subject,
                text_body=text_body,
                html_body=html_body or "",
                category=category,
            ),
            True,
        )
    )
    if created:

        def dispatch():
            try:
                if settings.EMAIL_BACKEND == "django.core.mail.backends.locmem.EmailBackend":
                    deliver_email_now(str(message.pk))
                else:
                    from identity.tasks import deliver_email_outbox

                    deliver_email_outbox.apply_async(args=[str(message.pk)])
            except Exception:
                logger.exception("Email dispatch could not be queued; outbox=%s", message.pk)

        if settings.EMAIL_BACKEND == "django.core.mail.backends.locmem.EmailBackend":
            dispatch()
        else:
            transaction.on_commit(dispatch)
    return message


def deliver_email_now(message_id):
    """Claim, deliver and finalize one outbox row with a fencing token."""
    import uuid
    from datetime import timedelta

    from django.utils import timezone

    from identity.models import EmailOutbox
    from identity.providers import get_email_provider

    now = timezone.now()
    claim = uuid.uuid4()
    with transaction.atomic():
        message = EmailOutbox.objects.select_for_update().filter(pk=message_id).first()
        if message is None or message.status in (EmailOutbox.Status.SENT, EmailOutbox.Status.DEAD):
            return "skipped"
        if (
            message.status in (EmailOutbox.Status.PENDING, EmailOutbox.Status.FAILED)
            and message.next_attempt_at > now
        ):
            return "deferred"
        if (
            message.status == EmailOutbox.Status.PROCESSING
            and message.lease_expires_at
            and message.lease_expires_at > now
        ):
            return "busy"
        if message.attempts >= message.max_attempts:
            message.status = EmailOutbox.Status.DEAD
            message.last_error = "max_attempts_exceeded"
            message.save(update_fields=["status", "last_error", "updated_at"])
            return "dead"
        message.status = EmailOutbox.Status.PROCESSING
        message.attempts += 1
        message.claim_token = claim
        message.lease_expires_at = now + timedelta(minutes=2)
        message.save(
            update_fields=["status", "attempts", "claim_token", "lease_expires_at", "updated_at"]
        )
        payload = {
            "recipient": message.recipient_email,
            "subject": message.subject,
            "text_body": message.text_body,
            "html_body": message.html_body or None,
        }

    try:
        provider_message_id = get_email_provider().send(**payload)
    except Exception as exc:
        with transaction.atomic():
            failed = (
                EmailOutbox.objects.select_for_update()
                .filter(pk=message_id, claim_token=claim)
                .first()
            )
            if failed is None:
                return "stale"
            failed.status = (
                EmailOutbox.Status.DEAD
                if failed.attempts >= failed.max_attempts
                else EmailOutbox.Status.FAILED
            )
            failed.last_error = exc.__class__.__name__[:200]
            failed.next_attempt_at = timezone.now() + timedelta(
                seconds=min(30 * (2 ** max(0, failed.attempts - 1)), 900)
            )
            failed.claim_token = None
            failed.lease_expires_at = None
            failed.save(
                update_fields=[
                    "status",
                    "last_error",
                    "next_attempt_at",
                    "claim_token",
                    "lease_expires_at",
                    "updated_at",
                ]
            )
        raise

    with transaction.atomic():
        sent = (
            EmailOutbox.objects.select_for_update().filter(pk=message_id, claim_token=claim).first()
        )
        if sent is None:
            return "stale"
        sent.status = EmailOutbox.Status.SENT
        sent.provider_message_id = provider_message_id or ""
        sent.sent_at = timezone.now()
        sent.last_error = ""
        sent.text_body = ""
        sent.html_body = ""
        sent.claim_token = None
        sent.lease_expires_at = None
        sent.save(
            update_fields=[
                "status",
                "provider_message_id",
                "sent_at",
                "last_error",
                "text_body",
                "html_body",
                "claim_token",
                "lease_expires_at",
                "updated_at",
            ]
        )
    return "sent"
