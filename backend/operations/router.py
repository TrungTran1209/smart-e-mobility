"""FastAPI router for P4 Operations endpoints (/api/v1/operations/...)."""

from __future__ import annotations

from typing import Any, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from backend.operations.audit_service import list_notifications, mark_notification_read, query_audit_logs
from backend.operations.dashboard_service import OperationsDashboardService
from backend.operations.incident_service import IncidentService
from backend.operations.redistribution_service import RedistributionService
from backend.operations.schemas import (
    ExternalIncidentEventRequest,
    IncidentCreateRequest,
    IncidentUpdateRequest,
    RedistributionGenerateRequest,
    RedistributionPlanCreateRequest,
    RedistributionPlanEditRequest,
    RedistributionPlanStatusRequest,
    TransferItemUpdateRequest,
)
from backend.shared.auth import ActorContext, require_permission
from backend.shared.database import get_db

router = APIRouter(prefix="/api/v1/operations", tags=["operations"])

# Default module-level service instances (replaceable in tests via dependency overrides or attributes)
dashboard_service = OperationsDashboardService()
incident_service = IncidentService()
redistribution_service = RedistributionService()


@router.get("/network/overview")
def get_network_overview(
    hub_id: Optional[str] = Query(default=None),
    zone: Optional[str] = Query(default=None),
    status_filter: Optional[str] = Query(default=None, alias="status"),
    severity: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
    _actor: ActorContext = Depends(require_permission("operations:read")),
) -> dict[str, Any]:
    return dashboard_service.get_network_overview(
        db=db,
        hub_id=hub_id,
        zone=zone,
        status_filter=status_filter,
        severity_filter=severity,
    )


@router.get("/hubs/{hub_id}/status")
def get_hub_operational_status(
    hub_id: str,
    db: Session = Depends(get_db),
    _actor: ActorContext = Depends(require_permission("operations:read")),
) -> dict[str, Any]:
    return dashboard_service.get_hub_detail(db=db, hub_id=hub_id)


@router.get("/incidents")
def list_incidents(
    status_filter: Optional[str] = Query(default=None, alias="status"),
    severity: Optional[str] = Query(default=None),
    hub_id: Optional[str] = Query(default=None),
    search: Optional[str] = Query(default=None),
    open_only: bool = Query(default=False),
    db: Session = Depends(get_db),
    _actor: ActorContext = Depends(require_permission("incident:read")),
) -> list[dict[str, Any]]:
    return incident_service.list_incidents(
        db=db,
        status=status_filter,
        severity=severity,
        hub_id=hub_id,
        search=search,
        open_only=open_only,
    )


@router.post("/incidents", status_code=status.HTTP_201_CREATED)
def create_incident(
    req: IncidentCreateRequest,
    db: Session = Depends(get_db),
    actor: ActorContext = Depends(require_permission("incident:write")),
) -> dict[str, Any]:
    return incident_service.create_manual_incident(db=db, req=req, actor=actor)


@router.post("/incidents/events", status_code=status.HTTP_201_CREATED)
def ingest_incident_event(
    req: ExternalIncidentEventRequest,
    db: Session = Depends(get_db),
    actor: ActorContext = Depends(require_permission("incident:ingest")),
) -> dict[str, Any]:
    return incident_service.ingest_external_event(db=db, req=req, actor=actor)


@router.get("/incidents/{incident_id}")
def get_incident_detail(
    incident_id: str,
    db: Session = Depends(get_db),
    _actor: ActorContext = Depends(require_permission("incident:read")),
) -> dict[str, Any]:
    return incident_service.get_incident(db=db, incident_id=incident_id)


@router.patch("/incidents/{incident_id}")
def update_incident(
    incident_id: str,
    req: IncidentUpdateRequest,
    db: Session = Depends(get_db),
    actor: ActorContext = Depends(require_permission("incident:write")),
) -> dict[str, Any]:
    return incident_service.update_incident(db=db, incident_id=incident_id, req=req, actor=actor)


@router.post("/redistribution/recommendations")
def generate_redistribution_recommendations(
    req: RedistributionGenerateRequest,
    db: Session = Depends(get_db),
    actor: ActorContext = Depends(require_permission("redistribution:write")),
) -> dict[str, Any]:
    return redistribution_service.generate_recommendations(db=db, req=req, actor=actor)


@router.get("/redistribution-plans")
def list_redistribution_plans(
    status_filter: Optional[str] = Query(default=None, alias="status"),
    db: Session = Depends(get_db),
    _actor: ActorContext = Depends(require_permission("redistribution:read")),
) -> list[dict[str, Any]]:
    return redistribution_service.list_plans(db=db, status=status_filter)


@router.post("/redistribution-plans", status_code=status.HTTP_201_CREATED)
def create_redistribution_plan(
    req: RedistributionPlanCreateRequest,
    db: Session = Depends(get_db),
    actor: ActorContext = Depends(require_permission("redistribution:write")),
) -> dict[str, Any]:
    return redistribution_service.create_plan(db=db, req=req, actor=actor)


@router.get("/redistribution-plans/{plan_id}")
def get_redistribution_plan(
    plan_id: str,
    db: Session = Depends(get_db),
    _actor: ActorContext = Depends(require_permission("redistribution:read")),
) -> dict[str, Any]:
    return redistribution_service.get_plan(db=db, plan_id=plan_id)


@router.put("/redistribution-plans/{plan_id}")
def edit_redistribution_plan(
    plan_id: str,
    req: RedistributionPlanEditRequest,
    db: Session = Depends(get_db),
    actor: ActorContext = Depends(require_permission("redistribution:write")),
) -> dict[str, Any]:
    return redistribution_service.edit_plan(db=db, plan_id=plan_id, req=req, actor=actor)


@router.patch("/redistribution-plans/{plan_id}/status")
def transition_redistribution_plan_status(
    plan_id: str,
    req: RedistributionPlanStatusRequest,
    db: Session = Depends(get_db),
    actor: ActorContext = Depends(require_permission("redistribution:write")),
) -> dict[str, Any]:
    return redistribution_service.transition_plan_status(
        db=db, plan_id=plan_id, req=req, actor=actor
    )


@router.patch("/redistribution-plans/{plan_id}/items/{item_id}")
def update_transfer_item(
    plan_id: str,
    item_id: str,
    req: TransferItemUpdateRequest,
    db: Session = Depends(get_db),
    actor: ActorContext = Depends(require_permission("redistribution:write")),
) -> dict[str, Any]:
    return redistribution_service.update_transfer_item(
        db=db, plan_id=plan_id, item_id=item_id, req=req, actor=actor
    )


@router.get("/audit-logs")
def get_audit_logs(
    entity_type: Optional[str] = Query(default=None),
    entity_id: Optional[str] = Query(default=None),
    actor_id: Optional[str] = Query(default=None),
    action: Optional[str] = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
    _actor: ActorContext = Depends(require_permission("audit:read")),
) -> list[dict[str, Any]]:
    return query_audit_logs(
        db=db,
        entity_type=entity_type,
        entity_id=entity_id,
        actor_id=actor_id,
        action=action,
        limit=limit,
    )


@router.get("/notifications")
def get_notifications(
    unread_only: bool = Query(default=False),
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
    _actor: ActorContext = Depends(require_permission("operations:read")),
) -> list[dict[str, Any]]:
    return list_notifications(db=db, unread_only=unread_only, limit=limit)


@router.patch("/notifications/{notification_id}/read")
def read_notification(
    notification_id: str,
    db: Session = Depends(get_db),
    _actor: ActorContext = Depends(require_permission("operations:read")),
) -> dict[str, Any]:
    res = mark_notification_read(db=db, notification_id=notification_id)
    if res is None:
        raise HTTPException(status_code=404, detail="Notification not found.")
    return res

