def record(actor, action, target, details=None):
    """Write one entry. Call it inside the same transaction as the change."""
    from .models import AuditEntry

    return AuditEntry.objects.create(
        actor=actor,
        action=action,
        target_type=target._meta.model_name,
        target_id=target.pk,
        details=details or {},
    )
