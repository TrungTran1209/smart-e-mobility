"""P1 Mobility business logic service."""

from typing import Optional

from fastapi import HTTPException

from backend.mobility import repository
from backend.mobility.models import Hub, ParkingStatus, Vehicle, VehicleStatus, VehicleType


def require_active_hub(hub_id: str) -> Hub:
    """Retrieve an active hub or raise 404."""
    hub = repository.get_hub(hub_id)
    if hub is None or not hub.active:
        raise HTTPException(status_code=404, detail="Hub not found or inactive")
    return hub


def capacity_metrics(hub_id: str) -> dict:
    """Calculate capacity utilization and warnings for a hub."""
    require_active_hub(hub_id)
    items = repository.list_spaces_by_hub(hub_id)
    total = len(items)
    usable = sum(s.status != ParkingStatus.UNAVAILABLE for s in items)
    occupied = sum(s.status == ParkingStatus.OCCUPIED for s in items)
    reserved = sum(s.status == ParkingStatus.RESERVED for s in items)

    # BR-CAP-02: Unavailable spaces leave denominator; Reserved still consumes capacity.
    physical = occupied / usable * 100 if usable else None
    effective = (occupied + reserved) / usable * 100 if usable else None

    return {
        "total_spaces": total,
        "usable_capacity": usable,
        "occupied": occupied,
        "reserved": reserved,
        "available": sum(s.status == ParkingStatus.AVAILABLE for s in items),
        "unavailable": total - usable,
        "spaces_available_for_return": max(0, usable - occupied - reserved),
        "physical_occupancy_percent": round(physical, 1) if physical is not None else None,
        "effective_utilization_percent": round(effective, 1) if effective is not None else None,
        "capacity_warning": effective is not None and effective >= 80,
        "capacity_status": "N/A" if usable == 0 else "Capacity Warning" if effective >= 80 else "Normal",
    }


def vehicle_payload(vehicle: Vehicle) -> dict:
    """Serialize a vehicle with computed battery warning flags."""
    low = vehicle.battery_percent <= 25
    return {
        **vehicle.model_dump(),
        "battery_status": "Low Battery" if low else "Normal",
        "low_battery": low,
    }


def list_hubs_summary(search: Optional[str] = None, sort_by_utilization: bool = False) -> list[dict]:
    """Return all active hubs enriched with capacity metrics."""
    result = []
    for hub in repository.list_hubs():
        if not hub.active or (search and search.casefold() not in f"{hub.name} {hub.address}".casefold()):
            continue
        result.append({**hub.model_dump(), **capacity_metrics(hub.id)})
    if sort_by_utilization:
        result.sort(
            key=lambda item: item["effective_utilization_percent"]
            if item["effective_utilization_percent"] is not None
            else -1,
            reverse=True,
        )
    return result


def get_hub_detail(hub_id: str) -> dict:
    """Return single hub detail with capacity metrics."""
    hub = require_active_hub(hub_id)
    return {**hub.model_dump(), **capacity_metrics(hub_id)}


def list_vehicles(
    hub_id: str,
    available_only: bool = False,
    vehicle_type: Optional[VehicleType] = None,
    status: Optional[VehicleStatus] = None,
) -> list[dict]:
    """List vehicles at a hub with optional availability, type, and status filters."""
    require_active_hub(hub_id)
    result = []
    for vehicle in repository.list_vehicles_by_hub(hub_id):
        if available_only and not (vehicle.status == VehicleStatus.AVAILABLE and vehicle.battery_percent > 25):
            continue
        if vehicle_type and vehicle.type != vehicle_type:
            continue
        if status and vehicle.status != status:
            continue
        result.append(vehicle_payload(vehicle))
    return result


def check_vehicle_availability(vehicle_id: str) -> dict:
    """Read-only check if a vehicle is available for reservation."""
    vehicle = repository.get_vehicle(vehicle_id)
    if vehicle is None:
        raise HTTPException(status_code=404, detail="Vehicle not found")
    # P2 final conflict check: read-only, no reservation is created here.
    return {
        "vehicle_id": vehicle_id,
        "available": vehicle.status == VehicleStatus.AVAILABLE and vehicle.battery_percent > 25,
    }


def list_parking_spaces(hub_id: str) -> dict:
    """List all parking spaces and state counts for a hub."""
    require_active_hub(hub_id)
    items = repository.list_spaces_by_hub(hub_id)
    counts = {s.value: sum(item.status == s for item in items) for s in ParkingStatus}
    return {
        "hub_id": hub_id,
        "counts": counts,
        "capacity": capacity_metrics(hub_id),
        "spaces": [s.model_dump() for s in items],
    }


def update_vehicle_status(vehicle_id: str, target_status_str: str, note: str) -> dict:
    """Update vehicle maintenance status enforcing valid transitions."""
    vehicle = repository.get_vehicle(vehicle_id)
    if vehicle is None:
        raise HTTPException(status_code=404, detail="Vehicle not found")

    try:
        target = VehicleStatus(target_status_str)
    except ValueError:
        raise HTTPException(status_code=422, detail="Invalid vehicle status")

    allowed = (
        (vehicle.status == VehicleStatus.AVAILABLE and target == VehicleStatus.MAINTENANCE)
        or (vehicle.status == VehicleStatus.MAINTENANCE and target == VehicleStatus.AVAILABLE)
    )
    if not allowed:
        raise HTTPException(
            status_code=409,
            detail=f"Cannot change vehicle status from {vehicle.status.value} to {target.value}",
        )

    vehicle.status = target
    repository.persist_vehicle(vehicle)
    warning = (
        "Low battery; vehicle is not rentable"
        if target == VehicleStatus.AVAILABLE and vehicle.battery_percent <= 25
        else None
    )
    return {"vehicle": vehicle_payload(vehicle), "warning": warning, "note": note}


def update_parking_status(space_id: str, target_status_str: str, note: str) -> dict:
    """Update parking space maintenance status enforcing valid transitions."""
    space = repository.get_space(space_id)
    if space is None:
        raise HTTPException(status_code=404, detail="Parking space not found")

    try:
        target = ParkingStatus(target_status_str)
    except ValueError:
        raise HTTPException(status_code=422, detail="Invalid parking status")

    if target == ParkingStatus.UNAVAILABLE:
        if space.status not in (ParkingStatus.AVAILABLE, ParkingStatus.UNAVAILABLE) or space.vehicle_id:
            raise HTTPException(status_code=409, detail="Only an empty space can be marked unavailable")
    elif target == ParkingStatus.AVAILABLE:
        if space.status != ParkingStatus.UNAVAILABLE:
            raise HTTPException(status_code=409, detail="Only an unavailable space can be restored")
    else:
        raise HTTPException(
            status_code=409,
            detail="P1 maintenance endpoint only supports Available/Unavailable transitions",
        )

    space.status = target
    repository.persist_space(space)
    return {"space": space.model_dump(), "capacity": capacity_metrics(space.hub_id), "note": note}

