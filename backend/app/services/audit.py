"""Audit logging service for all AquaOpt operational and user actions."""

from sqlalchemy.orm import Session
from app.models.db_models import ActivityLog


def log_activity(
    db: Session,
    username: str,
    action: str,
    module: str,
    details: str,
    user_id: int | None = None,
    entity_type: str | None = None,
    entity_id: str | None = None,
    severity: str = "info",
) -> ActivityLog:
    entry = ActivityLog(
        user_id=user_id,
        username=username,
        action=action,
        module=module,
        entity_type=entity_type,
        entity_id=entity_id,
        details=details,
        severity=severity,
    )
    db.add(entry)
    return entry
