"""Idempotent initial P4 demo seed (Incidents & Notifications) when database is empty."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.operations.incident_service import IncidentService
from backend.operations.orm_models import IncidentORM, IncidentType, Severity
from backend.operations.schemas import ExternalIncidentEventRequest, IncidentUpdateRequest
from backend.shared.auth import ActorContext, ActorRole


def seed_initial_p4_data(db: Session) -> bool:
    """Seed realistic campus operational incidents if none exist yet."""
    existing = db.scalars(select(IncidentORM.incident_id).limit(1)).first()
    if existing is not None:
        return False

    svc = IncidentService()
    ext_actor = ActorContext(
        actor_id="SYS-IOT-01",
        actor_name="Campus Telemetry Gateway",
        role=ActorRole.EXTERNAL_SYSTEM,
    )
    op_actor = ActorContext(
        actor_id="OP-01",
        actor_name="Station Operator 01",
        role=ActorRole.OPERATOR,
    )

    # 1. Charger fault at HUB_METRO (CP-MET-04) — NEW (ready for Operator to acknowledge & assign in Demo!)
    svc.ingest_external_event(
        db=db,
        req=ExternalIncidentEventRequest(
            event_type="ChargerFaultReported",
            incident_type=IncidentType.CHARGER_FAILURE,
            severity_hint=Severity.HIGH,
            hub_id="HUB_METRO",
            resource_type="CHARGING_POINT",
            resource_id="CP-MET-04",
            source="P3_CHARGING_EVENT_FIXTURE",
            description="Ground-fault interrupter tripped on connector CP-MET-04 during peak commuter arrival.",
            payload={"power_kw": 7.2, "connector_state": "Faulty"},
        ),
        actor=ext_actor,
    )

    # 2. Capacity warning at HUB_METRO (88.9% >= 80%) — NEW (matches Demo Step 3 & 4!)
    svc.ingest_external_event(
        db=db,
        req=ExternalIncidentEventRequest(
            event_type="HubCapacityChanged",
            incident_type=IncidentType.HUB_OVER_CAPACITY,
            severity_hint=Severity.HIGH,
            hub_id="HUB_METRO",
            resource_type="HUB",
            resource_id="HUB_METRO",
            source="P1_MOBILITY_MONITOR",
            description="HUB_METRO effective utilization reached 88.9% (only 1 return slot remaining).",
            payload={"effective_utilization_pct": 88.9, "spaces_available_for_return": 1},
        ),
        actor=ext_actor,
    )

    # 3. Vehicle breakdown EV-007 at HUB_LIBRARY — ACKNOWLEDGED & INVESTIGATING
    inc3 = svc.ingest_external_event(
        db=db,
        req=ExternalIncidentEventRequest(
            event_type="VehicleFaultReported",
            incident_type=IncidentType.VEHICLE_FAILURE,
            severity_hint=Severity.MEDIUM,
            hub_id="HUB_LIBRARY",
            resource_type="VEHICLE",
            resource_id="EV-007",
            source="P1_MAINTENANCE_FEED",
            description="Rear brake sensor drift reported on e-motorbike EV-007 (currently in Maintenance).",
            payload={"battery_percent": 55, "p1_status": "Maintenance"},
        ),
        actor=ext_actor,
    )
    svc.update_incident(
        db=db,
        incident_id=inc3["incident_id"],
        req=IncidentUpdateRequest(
            action="acknowledge",
            owner_id="OP-02",
            owner_name="Field Tech Minh",
            note="Technician dispatched to Central Library bay.",
        ),
        actor=op_actor,
    )
    svc.update_incident(
        db=db,
        incident_id=inc3["incident_id"],
        req=IncidentUpdateRequest(
            action="start_investigation",
            note="Inspecting rear caliper hall sensor wiring.",
        ),
        actor=op_actor,
    )
    return True

