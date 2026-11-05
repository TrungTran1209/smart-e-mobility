"""Append-only Audit Log and Notification service for P4 Operations & Simulation."""

from __future__ import annotations

import uuid
from typing import Any, Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.operations.orm_models import AuditLogORM, NotificationORM
from backend.shared.auth import ActorContext
from backend.shared.contracts import utc_iso, utc_now


def _gen_id(prefix: str) -> str:
    return f"{prefix}-{uuid.uuid4().hex[:10].upper()}"


def record_audit(
    db: Session,
    actor: ActorContext,
    action: str,
    entity_type: str,
    entity_id: str,
    old_value: Optional[dict[str, Any]] = None,
    new_value: Optional[dict[str, Any]] = None,
    reason: Optional[str] = None,
    correlation_id: Optional[str] = None,
) -> AuditLogORM:
    """Append an immutable audit log record (never mutates historical rows)."""
    entry = AuditLogORM(
        audit_id=_gen_id("AUD"),
        actor_id=actor.actor_id,
        actor_name=actor.actor_name,
        actor_role=actor.role.value,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        old_value=old_value,
        new_value=new_value,
        reason=reason,
        correlation_id=correlation_id,
        created_at=utc_now(),
    )
    db.add(entry)
    return entry


def create_notification(
    db: Session,
    severity: str,
    category: str,
    title: str,
    message: str,
    entity_type: str,
    entity_id: str,
) -> NotificationORM:
    """Create an operator notification alert."""
    notif = NotificationORM(
        notification_id=_gen_id("NTF"),
        severity=severity,
        category=category,
        title=title,
        message=message,
        entity_type=entity_type,
        entity_id=entity_id,
        is_read=False,
        created_at=utc_now(),
    )
    db.add(notif)
    return notif


def serialize_audit(row: AuditLogORM) -> dict[str, Any]:
    return {
        "audit_id": row.audit_id,
        "actor_id": row.actor_id,
        "actor_name": row.actor_name,
        "actor_role": row.actor_role,
        "action": row.action,
        "entity_type": row.entity_type,
        "entity_id": row.entity_id,
        "old_value": row.old_value,
        "new_value": row.new_value,
        "reason": row.reason,
        "correlation_id": row.correlation_id,
        "created_at": utc_iso(row.created_at),
    }


def query_audit_logs(
    db: Session,
    entity_type: Optional[str] = None,
    entity_id: Optional[str] = None,
    actor_id: Optional[str] = None,
    action: Optional[str] = None,
    limit: int = 100,
) -> list[dict[str, Any]]:
    stmt = select(AuditLogORM).order_by(AuditLogORM.created_at.desc())
    if entity_type:
        stmt = stmt.where(AuditLogORM.entity_type == entity_type)
    if entity_id:
        stmt = stmt.where(AuditLogORM.entity_id == entity_id)
    if actor_id:
        stmt = stmt.where(AuditLogORM.actor_id == actor_id)
    if action:
        stmt = stmt.where(AuditLogORM.action == action)
    stmt = stmt.limit(max(1, min(limit, 500)))
    return [serialize_audit(row) for row in db.scalars(stmt).all()]


def list_notifications(
    db: Session, unread_only: bool = False, limit: int = 50
) -> list[dict[str, Any]]:
    stmt = select(NotificationORM).order_by(NotificationORM.created_at.desc())
    if unread_only:
        stmt = stmt.where(NotificationORM.is_read.is_(False))
    stmt = stmt.limit(max(1, min(limit, 200)))
    return [
        {
            "notification_id": n.notification_id,
            "severity": n.severity,
            "category": n.category,
            "title": n.title,
            "message": n.message,
            "entity_type": n.entity_type,
            "entity_id": n.entity_id,
            "is_read": n.is_read,
            "created_at": utc_iso(n.created_at),
        }
        for n in db.scalars(stmt).all()
    ]


def mark_notification_read(db: Session, notification_id: str) -> Optional[dict[str, Any]]:
    notif = db.get(NotificationORM, notification_id)
    if notif is None:
        return None
    notif.is_read = True
    db.commit()
    return {"notification_id": notif.notification_id, "is_read": True}

