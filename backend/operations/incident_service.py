"""UC-P4-02: Operational Incident Management service (dedup, escalation, state guard, audit)."""

from __future__ import annotations

import uuid
from typing import Any, Optional

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.operations.audit_service import create_notification, record_audit
from backend.operations.orm_models import (
    SEVERITY_RANK,
    IncidentEventORM,
    IncidentORM,
    IncidentStatus,
    IncidentType,
    Severity,
)
from backend.operations.schemas import (
    ExternalIncidentEventRequest,
    IncidentCreateRequest,
    IncidentUpdateRequest,
)
from backend.shared.auth import ActorContext
from backend.shared.contracts import utc_iso, utc_now

# Valid state transitions per Specification Section 10 (Hình 10.1) & BR-OPS-05
ALLOWED_INCIDENT_TRANSITIONS: dict[IncidentStatus, set[IncidentStatus]] = {
    IncidentStatus.NEW: {IncidentStatus.ACKNOWLEDGED},
    IncidentStatus.ACKNOWLEDGED: {IncidentStatus.INVESTIGATING},
    IncidentStatus.INVESTIGATING: {IncidentStatus.MITIGATED, IncidentStatus.RESOLVED},
    IncidentStatus.MITIGATED: {IncidentStatus.INVESTIGATING, IncidentStatus.RESOLVED},
    IncidentStatus.RESOLVED: {IncidentStatus.CLOSED, IncidentStatus.INVESTIGATING},
    IncidentStatus.CLOSED: set(),
}

EVENT_TYPE_TO_INCIDENT_TYPE: dict[str, IncidentType] = {
    "VehicleFaultReported": IncidentType.VEHICLE_FAILURE,
    "ChargerFaultReported": IncidentType.CHARGER_FAILURE,
    "HubCapacityChanged": IncidentType.HUB_OVER_CAPACITY,
    "ReservationDemandChanged": IncidentType.VEHICLE_SHORTAGE,
    "ChargingQueueChanged": IncidentType.CHARGER_FAILURE,
    "SensorOutageReported": IncidentType.SENSOR_DATA_ISSUE,
}


def _next_incident_id(db: Session) -> str:
    count = len(db.scalars(select(IncidentORM.incident_id)).all())
    return f"INC-2026-{count + 1:04d}-{uuid.uuid4().hex[:4].upper()}"


def _new_event_id() -> str:
    return f"IEV-{uuid.uuid4().hex[:10].upper()}"


def classify_default_severity(
    incident_type: IncidentType,
    unlinked: bool,
    payload: Optional[dict[str, Any]] = None,
    hint: Optional[Severity] = None,
) -> Severity:
    """Classify initial incident severity using Section 6.1 rules."""
    if unlinked:
        return Severity.LOW if hint == Severity.LOW else Severity.MEDIUM
    if hint is not None:
        return hint

    meta = payload or {}
    if meta.get("in_use_failure") or meta.get("hub_offline"):
        return Severity.CRITICAL
    if meta.get("effective_utilization_pct", 0) >= 95 or meta.get("faulty_chargers", 0) >= 2:
        return Severity.HIGH
    if incident_type in {IncidentType.SERVICE_OUTAGE}:
        return Severity.CRITICAL
    if incident_type in {IncidentType.VEHICLE_FAILURE, IncidentType.CHARGER_FAILURE}:
        return Severity.HIGH
    if incident_type in {IncidentType.HUB_OVER_CAPACITY, IncidentType.VEHICLE_SHORTAGE}:
        return Severity.MEDIUM
    return Severity.LOW


def _escalate_severity_level(current: Severity) -> Severity:
    if current == Severity.LOW:
        return Severity.MEDIUM
    if current == Severity.MEDIUM:
        return Severity.HIGH
    return Severity.CRITICAL


def serialize_incident(inc: IncidentORM, include_events: bool = True) -> dict[str, Any]:
    data: dict[str, Any] = {
        "incident_id": inc.incident_id,
        "incident_type": inc.incident_type,
        "severity": inc.severity,
        "status": inc.status,
        "title": inc.title,
        "description": inc.description,
        "hub_id": inc.hub_id,
        "resource_type": inc.resource_type,
        "resource_id": inc.resource_id,
        "unlinked": inc.unlinked,
        "source": inc.source,
        "occurrence_count": inc.occurrence_count,
        "opened_at": utc_iso(inc.opened_at),
        "last_seen_at": utc_iso(inc.last_seen_at),
        "acknowledged_at": utc_iso(inc.acknowledged_at) if inc.acknowledged_at else None,
        "resolved_at": utc_iso(inc.resolved_at) if inc.resolved_at else None,
        "closed_at": utc_iso(inc.closed_at) if inc.closed_at else None,
        "owner_id": inc.owner_id,
        "owner_name": inc.owner_name,
        "evidence_note": inc.evidence_note,
        "root_cause": inc.root_cause,
        "resolution_summary": inc.resolution_summary,
        "created_by": inc.created_by,
        "updated_by": inc.updated_by,
        "version": inc.version,
        "allowed_actions": _compute_allowed_actions(IncidentStatus(inc.status)),
    }
    if include_events:
        data["events"] = [
            {
                "event_id": ev.event_id,
                "incident_id": ev.incident_id,
                "source": ev.source,
                "event_type": ev.event_type,
                "description": ev.description,
                "payload": ev.payload,
                "occurred_at": utc_iso(ev.occurred_at),
                "received_at": utc_iso(ev.received_at),
                "actor_id": ev.actor_id,
            }
            for ev in inc.events
        ]
    return data


def _compute_allowed_actions(status: IncidentStatus) -> list[str]:
    mapping: dict[IncidentStatus, list[str]] = {
        IncidentStatus.NEW: ["acknowledge", "assign", "add_note", "escalate"],
        IncidentStatus.ACKNOWLEDGED: ["start_investigation", "assign", "add_note", "escalate"],
        IncidentStatus.INVESTIGATING: ["mitigate", "resolve", "assign", "add_note", "escalate"],
        IncidentStatus.MITIGATED: ["resolve", "start_investigation", "assign", "add_note", "escalate"],
        IncidentStatus.RESOLVED: ["close", "reopen", "add_note"],
        IncidentStatus.CLOSED: [],
    }
    return mapping.get(status, [])


class IncidentService:
    """Manages incident intake, deduplication, severity escalation, and lifecycle transitions.

    Boundary rule: Never directly mutates P1/P2/P3 resource states.
    """

    def find_open_duplicate(
        self,
        db: Session,
        incident_type: str,
        hub_id: Optional[str],
        resource_type: Optional[str],
        resource_id: Optional[str],
    ) -> Optional[IncidentORM]:
        """Find a non-Closed incident matching resourceRef + incidentType + scope (BR-OPS-04)."""
        if not resource_id:
            return None
        stmt = (
            select(IncidentORM)
            .where(IncidentORM.status != IncidentStatus.CLOSED.value)
            .where(IncidentORM.incident_type == incident_type)
            .where(IncidentORM.resource_id == resource_id)
        )
        if hub_id:
            stmt = stmt.where(IncidentORM.hub_id == hub_id)
        if resource_type:
            stmt = stmt.where(IncidentORM.resource_type == resource_type)
        return db.scalars(stmt.order_by(IncidentORM.opened_at.desc())).first()

    def create_manual_incident(
        self, db: Session, req: IncidentCreateRequest, actor: ActorContext
    ) -> dict[str, Any]:
        unlinked = not bool(req.resource_id and req.resource_id.strip())
        severity = classify_default_severity(
            req.incident_type, unlinked=unlinked, hint=req.severity
        )
        return self._intake_or_deduplicate(
            db=db,
            incident_type=req.incident_type,
            severity=severity,
            title=req.title,
            description=req.description,
            hub_id=req.hub_id,
            resource_type=req.resource_type,
            resource_id=req.resource_id.strip() if req.resource_id else None,
            unlinked=unlinked,
            source=req.source,
            event_type="MANUAL_REPORT",
            payload={},
            actor=actor,
        )

    def ingest_external_event(
        self, db: Session, req: ExternalIncidentEventRequest, actor: ActorContext
    ) -> dict[str, Any]:
        inc_type = req.incident_type or EVENT_TYPE_TO_INCIDENT_TYPE.get(
            req.event_type, IncidentType.OTHER
        )
        unlinked = not bool(req.resource_id and req.resource_id.strip())
        severity = classify_default_severity(
            inc_type, unlinked=unlinked, payload=req.payload, hint=req.severity_hint
        )
        title = (
            f"[{inc_type.value}] {req.resource_id or 'Unlinked resource'} at {req.hub_id or 'Campus Network'}"
        )
        return self._intake_or_deduplicate(
            db=db,
            incident_type=inc_type,
            severity=severity,
            title=title,
            description=req.description,
            hub_id=req.hub_id,
            resource_type=req.resource_type,
            resource_id=req.resource_id.strip() if req.resource_id else None,
            unlinked=unlinked,
            source=req.source,
            event_type=req.event_type,
            payload=req.payload,
            actor=actor,
        )

    def _intake_or_deduplicate(
        self,
        db: Session,
        incident_type: IncidentType,
        severity: Severity,
        title: str,
        description: str,
        hub_id: Optional[str],
        resource_type: Optional[str],
        resource_id: Optional[str],
        unlinked: bool,
        source: str,
        event_type: str,
        payload: dict[str, Any],
        actor: ActorContext,
    ) -> dict[str, Any]:
        now = utc_now()
        existing = self.find_open_duplicate(
            db=db,
            incident_type=incident_type.value,
            hub_id=hub_id,
            resource_type=resource_type,
            resource_id=resource_id,
        )

        if existing is not None:
            old_snapshot = {
                "status": existing.status,
                "severity": existing.severity,
                "occurrence_count": existing.occurrence_count,
            }
            existing.occurrence_count += 1
            existing.last_seen_at = now
            existing.updated_by = actor.actor_id
            existing.version += 1

            # Recurring fault on a RESOLVED incident automatically reopens to INVESTIGATING (TC-OPS-09)
            reopened = False
            if existing.status == IncidentStatus.RESOLVED.value:
                existing.status = IncidentStatus.INVESTIGATING.value
                existing.resolved_at = None
                reopened = True

            # Automatic severity escalation (NIFR-OPS-03): higher incoming severity or >=3 occurrences
            old_sev = Severity(existing.severity)
            target_sev = old_sev
            if SEVERITY_RANK[severity] > SEVERITY_RANK[old_sev]:
                target_sev = severity
            elif existing.occurrence_count >= 3 and old_sev != Severity.CRITICAL:
                target_sev = _escalate_severity_level(old_sev)

            escalated = target_sev != old_sev
            if escalated:
                existing.severity = target_sev.value

            ev_desc = f"Deduplicated event #{existing.occurrence_count}: {description}"
            if reopened:
                ev_desc += " [Auto-reopened from RESOLVED due to recurring event]"
            if escalated:
                ev_desc += f" [Severity escalated {old_sev.value} -> {target_sev.value}]"

            db.add(
                IncidentEventORM(
                    event_id=_new_event_id(),
                    incident_id=existing.incident_id,
                    source=source,
                    event_type=event_type,
                    description=ev_desc,
                    payload=payload,
                    occurred_at=now,
                    received_at=now,
                    actor_id=actor.actor_id,
                )
            )

            if escalated:
                create_notification(
                    db=db,
                    severity=existing.severity,
                    category="INCIDENT_ESCALATION",
                    title=f"Severity Escalated to {existing.severity}: {existing.incident_id}",
                    message=ev_desc,
                    entity_type="INCIDENT",
                    entity_id=existing.incident_id,
                )
                record_audit(
                    db=db,
                    actor=actor,
                    action="INCIDENT_SEVERITY_ESCALATED",
                    entity_type="INCIDENT",
                    entity_id=existing.incident_id,
                    old_value=old_snapshot,
                    new_value={
                        "status": existing.status,
                        "severity": existing.severity,
                        "occurrence_count": existing.occurrence_count,
                    },
                    reason=ev_desc,
                )
            elif reopened:
                record_audit(
                    db=db,
                    actor=actor,
                    action="INCIDENT_AUTO_REOPENED",
                    entity_type="INCIDENT",
                    entity_id=existing.incident_id,
                    old_value=old_snapshot,
                    new_value={"status": existing.status, "occurrence_count": existing.occurrence_count},
                    reason="Recurring fault event received while incident was RESOLVED.",
                )

            db.commit()
            db.refresh(existing)
            return {**serialize_incident(existing), "deduplicated": True, "escalated": escalated}

        # Create brand-new Incident
        inc = IncidentORM(
            incident_id=_next_incident_id(db),
            incident_type=incident_type.value,
            severity=severity.value,
            status=IncidentStatus.NEW.value,
            title=title if not unlinked else f"[UNLINKED] {title}",
            description=description,
            hub_id=hub_id,
            resource_type=resource_type or ("UNLINKED" if unlinked else "UNKNOWN"),
            resource_id=resource_id,
            unlinked=unlinked,
            source=source,
            occurrence_count=1,
            opened_at=now,
            last_seen_at=now,
            created_by=actor.actor_id,
            updated_by=actor.actor_id,
            version=1,
        )
        db.add(inc)
        db.flush()

        db.add(
            IncidentEventORM(
                event_id=_new_event_id(),
                incident_id=inc.incident_id,
                source=source,
                event_type=event_type,
                description=f"Incident opened ({inc.severity}): {description}",
                payload=payload,
                occurred_at=now,
                received_at=now,
                actor_id=actor.actor_id,
            )
        )
        create_notification(
            db=db,
            severity=inc.severity,
            category="INCIDENT_CREATED",
            title=f"New {inc.severity} Incident: {inc.incident_id}",
            message=f"{inc.title} — {inc.description}",
            entity_type="INCIDENT",
            entity_id=inc.incident_id,
        )
        record_audit(
            db=db,
            actor=actor,
            action="INCIDENT_CREATED",
            entity_type="INCIDENT",
            entity_id=inc.incident_id,
            old_value=None,
            new_value={"status": inc.status, "severity": inc.severity, "resource_id": inc.resource_id},
            reason=description,
        )
        db.commit()
        db.refresh(inc)
        return {**serialize_incident(inc), "deduplicated": False, "escalated": False}

    def list_incidents(
        self,
        db: Session,
        status: Optional[str] = None,
        severity: Optional[str] = None,
        hub_id: Optional[str] = None,
        search: Optional[str] = None,
        open_only: bool = False,
    ) -> list[dict[str, Any]]:
        stmt = select(IncidentORM).order_by(IncidentORM.last_seen_at.desc())
        if open_only or (status and status.upper() == "OPEN"):
            stmt = stmt.where(IncidentORM.status != IncidentStatus.CLOSED.value)
        elif status and status.upper() != "ALL":
            stmt = stmt.where(IncidentORM.status == status.upper())

        if severity and severity.upper() != "ALL":
            stmt = stmt.where(IncidentORM.severity == severity.upper())
        if hub_id and hub_id.upper() != "ALL":
            stmt = stmt.where(IncidentORM.hub_id == hub_id)

        rows = list(db.scalars(stmt).all())
        if search and search.strip():
            q = search.strip().casefold()
            rows = [
                r
                for r in rows
                if q in (r.incident_id or "").casefold()
                or q in (r.resource_id or "").casefold()
                or q in (r.title or "").casefold()
                or q in (r.description or "").casefold()
            ]
        return [serialize_incident(r, include_events=False) for r in rows]

    def get_incident(self, db: Session, incident_id: str) -> dict[str, Any]:
        inc = db.get(IncidentORM, incident_id)
        if inc is None:
            raise HTTPException(status_code=404, detail=f"Incident '{incident_id}' not found.")
        return serialize_incident(inc, include_events=True)

    def update_incident(
        self,
        db: Session,
        incident_id: str,
        req: IncidentUpdateRequest,
        actor: ActorContext,
    ) -> dict[str, Any]:
        inc = db.get(IncidentORM, incident_id)
        if inc is None:
            raise HTTPException(status_code=404, detail=f"Incident '{incident_id}' not found.")

        now = utc_now()
        current_status = IncidentStatus(inc.status)
        action = req.action.strip().lower()

        old_state = {
            "status": inc.status,
            "severity": inc.severity,
            "owner_id": inc.owner_id,
            "owner_name": inc.owner_name,
        }

        if action == "add_note":
            if current_status == IncidentStatus.CLOSED:
                raise HTTPException(status_code=409, detail="Cannot add note to a CLOSED incident.")
            if not req.note or not req.note.strip():
                raise HTTPException(status_code=422, detail="Note content is required.")
            inc.updated_by = actor.actor_id
            inc.version += 1
            db.add(
                IncidentEventORM(
                    event_id=_new_event_id(),
                    incident_id=inc.incident_id,
                    source="OPERATOR",
                    event_type="NOTE_ADDED",
                    description=req.note.strip(),
                    payload={},
                    occurred_at=now,
                    received_at=now,
                    actor_id=actor.actor_id,
                )
            )
            db.commit()
            db.refresh(inc)
            return serialize_incident(inc)

        if action == "assign":
            if current_status == IncidentStatus.CLOSED:
                raise HTTPException(status_code=409, detail="Cannot reassign a CLOSED incident.")
            owner_id = (req.owner_id or actor.actor_id).strip()
            owner_name = (req.owner_name or actor.actor_name).strip()
            inc.owner_id = owner_id
            inc.owner_name = owner_name
            # Assigning a NEW incident also transitions New -> Acknowledged per Section 10 table
            if current_status == IncidentStatus.NEW:
                inc.status = IncidentStatus.ACKNOWLEDGED.value
                inc.acknowledged_at = now
            inc.updated_by = actor.actor_id
            inc.version += 1
            desc = f"Assigned owner to {owner_name} ({owner_id})."
            if req.note:
                desc += f" Note: {req.note.strip()}"
            db.add(
                IncidentEventORM(
                    event_id=_new_event_id(),
                    incident_id=inc.incident_id,
                    source="OPERATOR",
                    event_type="OWNER_ASSIGNED",
                    description=desc,
                    payload={"owner_id": owner_id, "owner_name": owner_name},
                    occurred_at=now,
                    received_at=now,
                    actor_id=actor.actor_id,
                )
            )
            record_audit(
                db=db,
                actor=actor,
                action="INCIDENT_ASSIGNED",
                entity_type="INCIDENT",
                entity_id=inc.incident_id,
                old_value=old_state,
                new_value={"status": inc.status, "owner_id": inc.owner_id, "owner_name": inc.owner_name},
                reason=req.note or desc,
            )
            db.commit()
            db.refresh(inc)
            return serialize_incident(inc)

        if action == "escalate":
            if current_status == IncidentStatus.CLOSED:
                raise HTTPException(status_code=409, detail="Cannot escalate a CLOSED incident.")
            cur_sev = Severity(inc.severity)
            next_sev = req.target_severity or _escalate_severity_level(cur_sev)
            if SEVERITY_RANK[next_sev] <= SEVERITY_RANK[cur_sev]:
                raise HTTPException(
                    status_code=409,
                    detail=f"Escalation target severity must be higher than current severity ({cur_sev.value}).",
                )
            inc.severity = next_sev.value
            inc.updated_by = actor.actor_id
            inc.version += 1
            desc = f"Severity escalated {cur_sev.value} -> {next_sev.value}. {req.note or ''}".strip()
            db.add(
                IncidentEventORM(
                    event_id=_new_event_id(),
                    incident_id=inc.incident_id,
                    source="OPERATOR",
                    event_type="SEVERITY_ESCALATED",
                    description=desc,
                    payload={"from": cur_sev.value, "to": next_sev.value},
                    occurred_at=now,
                    received_at=now,
                    actor_id=actor.actor_id,
                )
            )
            create_notification(
                db=db,
                severity=inc.severity,
                category="INCIDENT_ESCALATION",
                title=f"Incident {inc.incident_id} escalated to {inc.severity}",
                message=desc,
                entity_type="INCIDENT",
                entity_id=inc.incident_id,
            )
            record_audit(
                db=db,
                actor=actor,
                action="INCIDENT_SEVERITY_ESCALATED",
                entity_type="INCIDENT",
                entity_id=inc.incident_id,
                old_value=old_state,
                new_value={"severity": inc.severity, "status": inc.status},
                reason=req.note or desc,
            )
            db.commit()
            db.refresh(inc)
            return serialize_incident(inc)

        # Map lifecycle action -> target status
        action_to_target: dict[str, IncidentStatus] = {
            "acknowledge": IncidentStatus.ACKNOWLEDGED,
            "start_investigation": IncidentStatus.INVESTIGATING,
            "mitigate": IncidentStatus.MITIGATED,
            "resolve": IncidentStatus.RESOLVED,
            "close": IncidentStatus.CLOSED,
            "reopen": IncidentStatus.INVESTIGATING,
        }
        if action not in action_to_target:
            raise HTTPException(status_code=422, detail=f"Unsupported incident action '{req.action}'.")

        target_status = action_to_target[action]
        if action == "reopen" and current_status != IncidentStatus.RESOLVED:
            raise HTTPException(
                status_code=409,
                detail=f"Invalid state transition: reopen is only allowed from RESOLVED (current: {current_status.value}).",
            )

        if target_status not in ALLOWED_INCIDENT_TRANSITIONS.get(current_status, set()):
            raise HTTPException(
                status_code=409,
                detail=(
                    f"Invalid incident state transition from {current_status.value} "
                    f"to {target_status.value} (BR-OPS-05)."
                ),
            )

        # Business validations per transition
        if target_status == IncidentStatus.ACKNOWLEDGED:
            inc.acknowledged_at = now
            if req.owner_id:
                inc.owner_id = req.owner_id.strip()
                inc.owner_name = (req.owner_name or req.owner_id).strip()
            elif not inc.owner_id:
                inc.owner_id = actor.actor_id
                inc.owner_name = actor.actor_name

        elif target_status == IncidentStatus.MITIGATED:
            if not (req.note and req.note.strip()):
                raise HTTPException(
                    status_code=422,
                    detail="Mitigation workaround note is required when moving to MITIGATED.",
                )

        elif target_status == IncidentStatus.RESOLVED:
            summary = (req.resolution_summary or "").strip()
            evidence = (req.evidence_note or inc.evidence_note or "").strip()
            if not summary or not evidence:
                raise HTTPException(
                    status_code=422,
                    detail="Both resolution_summary and evidence_note are required to mark an incident RESOLVED (TC-OPS-08).",
                )
            inc.resolution_summary = summary
            inc.evidence_note = evidence
            if req.root_cause and req.root_cause.strip():
                inc.root_cause = req.root_cause.strip()
            inc.resolved_at = now

        elif target_status == IncidentStatus.CLOSED:
            if not actor.has_permission("incident:close") and not actor.has_permission("incident:write"):
                raise HTTPException(status_code=403, detail="Insufficient permission to close incident.")
            root_cause = (req.root_cause or inc.root_cause or "").strip()
            summary = (req.resolution_summary or inc.resolution_summary or "").strip()
            if not root_cause or not summary:
                raise HTTPException(
                    status_code=422,
                    detail="Both root_cause and resolution_summary are required before closing an incident (UC-P4-02 10a).",
                )
            inc.root_cause = root_cause
            inc.resolution_summary = summary
            inc.closed_at = now

        elif action == "reopen":
            if not (req.note and req.note.strip()):
                raise HTTPException(status_code=422, detail="Reason note is required to reopen an incident.")
            inc.resolved_at = None

        inc.status = target_status.value
        inc.updated_by = actor.actor_id
        inc.version += 1

        event_desc = (
            f"State transition {current_status.value} -> {target_status.value}"
            + (f": {req.note.strip()}" if req.note else "")
        )
        db.add(
            IncidentEventORM(
                event_id=_new_event_id(),
                incident_id=inc.incident_id,
                source="OPERATOR",
                event_type=f"STATUS_{target_status.value}" if action != "reopen" else "INCIDENT_REOPENED",
                description=event_desc,
                payload={
                    "from_status": current_status.value,
                    "to_status": target_status.value,
                    "evidence_note": inc.evidence_note,
                    "root_cause": inc.root_cause,
                    "resolution_summary": inc.resolution_summary,
                },
                occurred_at=now,
                received_at=now,
                actor_id=actor.actor_id,
            )
        )
        record_audit(
            db=db,
            actor=actor,
            action=f"INCIDENT_{action.upper()}",
            entity_type="INCIDENT",
            entity_id=inc.incident_id,
            old_value=old_state,
            new_value={
                "status": inc.status,
                "severity": inc.severity,
                "owner_id": inc.owner_id,
                "root_cause": inc.root_cause,
                "resolution_summary": inc.resolution_summary,
            },
            reason=req.note or inc.resolution_summary or event_desc,
        )
        db.commit()
        db.refresh(inc)
        return serialize_incident(inc)

