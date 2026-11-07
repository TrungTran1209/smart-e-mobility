"""P1 Mobility API Router."""

from typing import Optional

from backend.shared.auth import ActorContext, require_permission
from fastapi import APIRouter, Depends, Query

from backend.mobility import service
from backend.mobility.models import MaintenanceUpdate, VehicleStatus, VehicleType

router = APIRouter(prefix="/api/v1/mobility", tags=["mobility"])


@router.get("/hubs")
def list_hubs(
    search: Optional[str] = Query(None, description="Search hub name or address"),
    sort_by_utilization: bool = False,
    _actor: ActorContext = Depends(require_permission("mobility:read")),
) -> list[dict]:
    return service.list_hubs_summary(search=search, sort_by_utilization=sort_by_utilization)


@router.get("/hubs/{hub_id}")
def get_hub_detail(
    hub_id: str,
    _actor: ActorContext = Depends(require_permission("mobility:read")),
) -> dict:
    return service.get_hub_detail(hub_id)


@router.get("/hubs/{hub_id}/vehicles")
def list_vehicles(
    hub_id: str,
    available_only: bool = False,
    vehicle_type: Optional[VehicleType] = None,
    status: Optional[VehicleStatus] = None,
    _actor: ActorContext = Depends(require_permission("mobility:read")),
) -> list[dict]:
    return service.list_vehicles(
        hub_id=hub_id,
        available_only=available_only,
        vehicle_type=vehicle_type,
        status=status,
    )


@router.get("/vehicles/{vehicle_id}/availability")
def check_vehicle_availability(
    vehicle_id: str,
    _actor: ActorContext = Depends(require_permission("mobility:read")),
) -> dict:
    return service.check_vehicle_availability(vehicle_id)


@router.get("/hubs/{hub_id}/parking-spaces")
def list_parking_spaces(
    hub_id: str,
    _actor: ActorContext = Depends(require_permission("mobility:read")),
) -> dict:
    return service.list_parking_spaces(hub_id)


@router.get("/hubs/{hub_id}/capacity")
def get_hub_capacity(
    hub_id: str,
    _actor: ActorContext = Depends(require_permission("mobility:read")),
) -> dict:
    return {"hub_id": hub_id, **service.capacity_metrics(hub_id)}


@router.patch("/vehicles/{vehicle_id}/status")
def update_vehicle_status(
    vehicle_id: str,
    update: MaintenanceUpdate,
    _actor: ActorContext = Depends(require_permission("mobility:write")),
) -> dict:
    return service.update_vehicle_status(
        vehicle_id=vehicle_id,
        target_status_str=update.status,
        note=update.note,
    )


@router.patch("/parking-spaces/{space_id}/status")
def update_parking_status(
    space_id: str,
    update: MaintenanceUpdate,
    _actor: ActorContext = Depends(require_permission("mobility:write")),
) -> dict:
    return service.update_parking_status(
        space_id=space_id,
        target_status_str=update.status,
        note=update.note,
    )

