"""SQLAlchemy ORM models for P4 Operations domain."""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any, Optional

from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.shared.contracts import utc_now
from backend.shared.database import Base


class IncidentType(str, Enum):
    VEHICLE_FAILURE = "VEHICLE_FAILURE"
    CHARGER_FAILURE = "CHARGER_FAILURE"
    HUB_OVER_CAPACITY = "HUB_OVER_CAPACITY"
    VEHICLE_SHORTAGE = "VEHICLE_SHORTAGE"
    SENSOR_DATA_ISSUE = "SENSOR_DATA_ISSUE"
    SERVICE_OUTAGE = "SERVICE_OUTAGE"
    OTHER = "OTHER"


class Severity(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


SEVERITY_RANK: dict[Severity, int] = {
    Severity.LOW: 1,
    Severity.MEDIUM: 2,
    Severity.HIGH: 3,
    Severity.CRITICAL: 4,
}


class IncidentStatus(str, Enum):
    NEW = "NEW"
    ACKNOWLEDGED = "ACKNOWLEDGED"
    INVESTIGATING = "INVESTIGATING"
    MITIGATED = "MITIGATED"
    RESOLVED = "RESOLVED"
    CLOSED = "CLOSED"


class PlanStatus(str, Enum):
    DRAFT = "DRAFT"
    PROPOSED = "PROPOSED"
    APPROVED = "APPROVED"
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"


class TransferItemStatus(str, Enum):
    PENDING = "PENDING"
    DISPATCHED = "DISPATCHED"
    IN_PROGRESS = "IN_PROGRESS"
    ARRIVED = "ARRIVED"
    BLOCKED = "BLOCKED"
    CANCELLED = "CANCELLED"


class SyncStatus(str, Enum):
    NOT_APPLICABLE = "NOT_APPLICABLE"
    NOT_STARTED = "NOT_STARTED"
    PENDING = "PENDING"
    SYNCED = "SYNCED"
    CONFLICT = "CONFLICT"


class OperationalSnapshotORM(Base):
    __tablename__ = "p4_operational_snapshots"

    snapshot_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    captured_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    source_versions: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    source_freshness: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    source_hashes: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    payload: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    checksum: Mapped[str] = mapped_column(String(128), nullable=False)
    is_immutable: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class IncidentORM(Base):
    __tablename__ = "p4_incidents"

    incident_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    incident_type: Mapped[str] = mapped_column(String(48), nullable=False)
    severity: Mapped[str] = mapped_column(String(16), nullable=False)
    status: Mapped[str] = mapped_column(String(24), nullable=False, default=IncidentStatus.NEW.value)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    hub_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    resource_type: Mapped[Optional[str]] = mapped_column(String(48), nullable=True)
    resource_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    unlinked: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    source: Mapped[str] = mapped_column(String(64), nullable=False)
    occurrence_count: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    opened_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    last_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    acknowledged_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    resolved_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    closed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    owner_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    owner_name: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    evidence_note: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    root_cause: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    resolution_summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_by: Mapped[str] = mapped_column(String(64), nullable=False)
    updated_by: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)

    events: Mapped[list[IncidentEventORM]] = relationship(
        "IncidentEventORM",
        back_populates="incident",
        order_by="IncidentEventORM.occurred_at.asc()",
        cascade="all, delete-orphan",
    )


class IncidentEventORM(Base):
    __tablename__ = "p4_incident_events"

    event_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    incident_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("p4_incidents.incident_id"), nullable=False
    )
    source: Mapped[str] = mapped_column(String(64), nullable=False)
    event_type: Mapped[str] = mapped_column(String(64), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    payload: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    received_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    actor_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)

    incident: Mapped[IncidentORM] = relationship("IncidentORM", back_populates="events")


class RedistributionPlanORM(Base):
    __tablename__ = "p4_redistribution_plans"

    plan_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    status: Mapped[str] = mapped_column(String(24), nullable=False, default=PlanStatus.DRAFT.value)
    horizon_minutes: Mapped[int] = mapped_column(Integer, nullable=False, default=60)
    snapshot_id: Mapped[Optional[str]] = mapped_column(
        String(64), ForeignKey("p4_operational_snapshots.snapshot_id"), nullable=True
    )
    source_hub_id: Mapped[str] = mapped_column(String(64), nullable=False)
    target_hub_id: Mapped[str] = mapped_column(String(64), nullable=False)
    recommended_quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    estimated_duration_minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    projected_utilization_pct: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    expected_shortage_reduction: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    rationale: Mapped[str] = mapped_column(Text, nullable=False)
    constraint_checks: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list, nullable=False)
    reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    rejection_or_cancel_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    dispatch_lead: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    sync_status: Mapped[str] = mapped_column(
        String(32), default=SyncStatus.NOT_APPLICABLE.value, nullable=False
    )
    source_run_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    source_recommendation_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    created_by: Mapped[str] = mapped_column(String(64), nullable=False)
    updated_by: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    approved_by: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    approved_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)

    items: Mapped[list[TransferItemORM]] = relationship(
        "TransferItemORM",
        back_populates="plan",
        order_by="TransferItemORM.item_id.asc()",
        cascade="all, delete-orphan",
    )


class TransferItemORM(Base):
    __tablename__ = "p4_transfer_items"

    item_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    plan_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("p4_redistribution_plans.plan_id"), nullable=False
    )
    vehicle_id: Mapped[str] = mapped_column(String(64), nullable=False)
    vehicle_type: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    battery_percent: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    source_hub_id: Mapped[str] = mapped_column(String(64), nullable=False)
    target_hub_id: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str] = mapped_column(
        String(24), default=TransferItemStatus.PENDING.value, nullable=False
    )
    p1_sync_status: Mapped[str] = mapped_column(
        String(32), default=SyncStatus.NOT_STARTED.value, nullable=False
    )
    assigned_to: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    planned_departure: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    actual_departure: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    actual_arrival: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    note: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    exception_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    plan: Mapped[RedistributionPlanORM] = relationship("RedistributionPlanORM", back_populates="items")


class NotificationORM(Base):
    __tablename__ = "p4_notifications"

    notification_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    severity: Mapped[str] = mapped_column(String(16), nullable=False)
    category: Mapped[str] = mapped_column(String(48), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    entity_type: Mapped[str] = mapped_column(String(48), nullable=False)
    entity_id: Mapped[str] = mapped_column(String(64), nullable=False)
    is_read: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class AuditLogORM(Base):
    __tablename__ = "p4_audit_logs"

    audit_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    actor_id: Mapped[str] = mapped_column(String(64), nullable=False)
    actor_name: Mapped[str] = mapped_column(String(128), nullable=False)
    actor_role: Mapped[str] = mapped_column(String(32), nullable=False)
    action: Mapped[str] = mapped_column(String(64), nullable=False)
    entity_type: Mapped[str] = mapped_column(String(48), nullable=False)
    entity_id: Mapped[str] = mapped_column(String(64), nullable=False)
    old_value: Mapped[Optional[dict[str, Any]]] = mapped_column(JSON, nullable=True)
    new_value: Mapped[Optional[dict[str, Any]]] = mapped_column(JSON, nullable=True)
    reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    correlation_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

