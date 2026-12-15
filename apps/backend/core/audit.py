from core.models import AuditEvent


def record_audit(
    action, actor=None, organisation=None, target_type="", target_id="", metadata=None
):
    """Append an audit event. Callers must already be inside the correct
    tenant/user context; this helper performs no authorisation itself."""
    return AuditEvent.objects.create(
        organisation=organisation,
        actor=actor,
        action=action,
        target_type=target_type,
        target_id=str(target_id) if target_id else "",
        metadata=metadata or {},
    )
