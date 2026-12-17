"""Provider adapters for AgriFlow transactional email.

Business services depend on this small contract rather than a vendor SDK.
Django's configured backend remains the default transport; Brevo and Resend
are optional platform transports selected through EMAIL_PROVIDER.
"""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from abc import ABC, abstractmethod

from django.conf import settings
from django.core.mail import EmailMultiAlternatives, get_connection


class EmailDeliveryError(Exception):
    """A delivery failure safe to persist without provider secrets."""


class EmailProvider(ABC):
    @abstractmethod
    def send(
        self, *, recipient: str, subject: str, text_body: str, html_body: str | None = None
    ) -> str | None:
        """Send one message and return a provider message identifier if available."""


class DjangoBackendProvider(EmailProvider):
    def send(self, *, recipient, subject, text_body, html_body=None):
        connection = get_connection(fail_silently=False)
        message = EmailMultiAlternatives(
            subject=subject,
            body=text_body,
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=[recipient],
            connection=connection,
        )
        if html_body:
            message.attach_alternative(html_body, "text/html")
        sent = message.send(fail_silently=False)
        if sent != 1:
            raise EmailDeliveryError("django_backend_rejected_message")
        return None


class _JsonApiProvider(EmailProvider):
    endpoint: str
    auth_header: str

    def _post(self, payload, api_key):
        if not api_key:
            raise EmailDeliveryError("email_provider_not_configured")
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json",
        }
        headers[self.auth_header] = (
            f"Bearer {api_key}" if self.auth_header == "Authorization" else api_key
        )
        request = urllib.request.Request(
            self.endpoint,
            data=json.dumps(payload).encode("utf-8"),
            headers=headers,
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=15) as response:
                data = json.loads(response.read().decode("utf-8") or "{}")
                return data.get("messageId") or data.get("id")
        except urllib.error.HTTPError as exc:
            # Do not persist provider response bodies: they may contain PII.
            raise EmailDeliveryError(f"provider_http_{exc.code}") from None
        except (urllib.error.URLError, TimeoutError, OSError):
            raise EmailDeliveryError("provider_transport_error") from None


class BrevoProvider(_JsonApiProvider):
    endpoint = "https://api.brevo.com/v3/smtp/email"
    auth_header = "api-key"

    def send(self, *, recipient, subject, text_body, html_body=None):
        sender_email = settings.DEFAULT_FROM_EMAIL
        from email.utils import parseaddr

        sender_name, sender_address = parseaddr(sender_email)
        payload = {
            "sender": {"name": sender_name or "AgriFlow", "email": sender_address},
            "to": [{"email": recipient}],
            "subject": subject,
            "textContent": text_body,
        }
        if html_body:
            payload["htmlContent"] = html_body
        return self._post(payload, getattr(settings, "BREVO_API_KEY", ""))


class ResendProvider(_JsonApiProvider):
    endpoint = "https://api.resend.com/emails"
    auth_header = "Authorization"

    def send(self, *, recipient, subject, text_body, html_body=None):
        payload = {
            "from": settings.DEFAULT_FROM_EMAIL,
            "to": [recipient],
            "subject": subject,
            "text": text_body,
        }
        if html_body:
            payload["html"] = html_body
        return self._post(payload, getattr(settings, "RESEND_API_KEY", ""))


def get_email_provider() -> EmailProvider:
    provider = getattr(settings, "EMAIL_PROVIDER", "django").strip().lower()
    providers = {
        "django": DjangoBackendProvider,
        "smtp": DjangoBackendProvider,
        "brevo": BrevoProvider,
        "resend": ResendProvider,
    }
    try:
        return providers[provider]()
    except KeyError:
        raise EmailDeliveryError("unsupported_email_provider") from None
