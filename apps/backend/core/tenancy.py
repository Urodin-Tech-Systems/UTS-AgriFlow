"""Transaction-scoped tenant context (ADR-0004).

Every tenant-scoped service operation must run inside ``tenant_context``
(or ``user_context`` for membership resolution) so the PostgreSQL
transaction-local settings below are established from *verified*
server-side values — never from client-supplied identifiers alone.
``set_config(..., true)`` is transaction-local: the setting dies at
transaction end, so pooled/reused connections cannot leak context.
"""

from contextlib import contextmanager

from django.db import connection


def _set_local(*, organisation_id=None, user_id=None, user_email=None):
    # Transaction-local settings only exist on PostgreSQL. On the SQLite
    # development fallback there is no RLS to configure, so this is a
    # no-op; RLS behaviour is verified by the PostgreSQL test suite.
    if connection.vendor != "postgresql":
        return
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT set_config('app.current_org', %s, true), "
            "set_config('app.current_user', %s, true), "
            "set_config('app.current_email', %s, true)",
            [
                str(organisation_id) if organisation_id else "",
                str(user_id) if user_id else "",
                (user_email or "").lower(),
            ],
        )


@contextmanager
def tenant_context(organisation_id, user_id=None, user_email=None):
    """Run the wrapped block in one transaction scoped to an organisation."""
    from django.db import transaction

    with transaction.atomic():
        _set_local(organisation_id=organisation_id, user_id=user_id, user_email=user_email)
        yield


@contextmanager
def user_context(user_id, user_email=None):
    """Run in one transaction scoped only to the authenticated user.

    Used to resolve the user's own memberships/invitations before an
    organisation context is established. ``app.current_org`` is empty,
    so organisation-wide tenant tables deny access in this context.
    """
    from django.db import transaction

    with transaction.atomic():
        _set_local(user_id=user_id, user_email=user_email)
        yield
