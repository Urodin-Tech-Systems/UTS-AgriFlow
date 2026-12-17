"""Celery tasks for durable email delivery and lease recovery."""

from celery import shared_task
from django.db import transaction
from django.utils import timezone

from identity.email import deliver_email_now
from identity.models import EmailOutbox


@shared_task(
    bind=True,
    name="identity.deliver_email_outbox",
    autoretry_for=(Exception,),
    retry_backoff=True,
    retry_backoff_max=900,
    retry_jitter=True,
    max_retries=4,
)
def deliver_email_outbox(self, message_id):
    return deliver_email_now(message_id)


@shared_task(name="identity.sweep_email_outbox")
def sweep_email_outbox():
    """Recover broker-lost pending rows and messages left behind by dead workers."""
    now = timezone.now()
    with transaction.atomic():
        EmailOutbox.objects.filter(
            status=EmailOutbox.Status.PROCESSING,
            lease_expires_at__lte=now,
        ).update(
            status=EmailOutbox.Status.PENDING,
            claim_token=None,
            lease_expires_at=None,
            next_attempt_at=now,
        )
        EmailOutbox.objects.filter(
            status=EmailOutbox.Status.FAILED,
            next_attempt_at__lte=now,
            attempts__lt=5,
        ).update(status=EmailOutbox.Status.PENDING)
        due_ids = list(
            EmailOutbox.objects.filter(
                status=EmailOutbox.Status.PENDING,
                next_attempt_at__lte=now,
                attempts__lt=5,
            )
            .order_by("created_at")
            .values_list("pk", flat=True)[:100]
        )
    queued = 0
    for message_id in due_ids:
        deliver_email_outbox.apply_async(args=[str(message_id)])
        queued += 1
    return {"queued": queued}
