from core.models import AuditEvent


def record_audit(
    action,
    actor=None,
    organisation=None,
    target_type="",
    target_id="",
    metadata=None,
    organisation_id=None,
):
    """Append an audit event. Callers must already be inside the correct
    tenant/user context; this helper performs no authorisation itself.

    ``organisation_id`` is accepted as an alias for convenience at call
    sites that only hold the organisation UUID (several organisation
    services do); passing both is an error."""
    if organisation is not None and organisation_id is not None:
        raise TypeError("Pass only one of organisation and organisation_id.")
    kwargs = {}
    if organisation is not None:
        kwargs["organisation"] = organisation
    elif organisation_id is not None:
        kwargs["organisation_id"] = organisation_id
    return AuditEvent.objects.create(
        actor=actor,
        action=action,
        target_type=target_type,
        target_id=str(target_id) if target_id else "",
        metadata=metadata or {},
        **kwargs,
    )
