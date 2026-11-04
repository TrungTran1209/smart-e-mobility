"""P1 Mobility Hub and Vehicle REST API backed by demo seed data."""

from enum import Enum
import json
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field


class VehicleType(str, Enum):
    BIKE = "BIKE"
    MOTORBIKE = "MOTORBIKE"


class VehicleStatus(str, Enum):
    AVAILABLE = "Available"
    RESERVED = "Reserved"
    IN_USE = "In Use"
    CHARGING = "Charging"
    MAINTENANCE = "Maintenance"


class ParkingStatus(str, Enum):
    AVAILABLE = "Available"
    RESERVED = "Reserved"
    OCCUPIED = "Occupied"
    UNAVAILABLE = "Unavailable"


class Hub(BaseModel):
    id: str
    name: str
    address: str
    latitude: float
    longitude: float
    active: bool = True


class Vehicle(BaseModel):
    id: str
    type: VehicleType
    hub_id: str
    parking_space_id: Optional[str] = None
    battery_percent: int = Field(ge=0, le=100)
    status: VehicleStatus


class ParkingSpace(BaseModel):
    id: str
    hub_id: str
    kind: str = "Standard"
    status: ParkingStatus
    vehicle_id: Optional[str] = None


class MaintenanceUpdate(BaseModel):
    status: str
    note: str = Field(min_length=1, max_length=500)


app = FastAPI(title="Smart E-Mobility — Mobility API", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["GET", "PATCH"],
    allow_headers=["Content-Type"],
)
hubs: dict[str, Hub] = {}
spaces: dict[str, ParkingSpace] = {}
vehicles: dict[str, Vehicle] = {}


def seed() -> None:
    """Load the shared P1 seed file into the in-memory demo repository."""
    if spaces:
        return
    seed_path = Path(__file__).resolve().parents[2] / "database" / "seeds" / "p1_seed.json"
    data = json.loads(seed_path.read_text(encoding="utf-8"))
    hubs.update({item["id"]: Hub(**item) for item in data["hubs"]})
    spaces.update({item["id"]: ParkingSpace(**item) for item in data["parking_spaces"]})
    vehicles.update({item["id"]: Vehicle(**item) for item in data["vehicles"]})


seed()


def get_hub(hub_id: str) -> Hub:
    hub = hubs.get(hub_id)
    if hub is None or not hub.active:
        raise HTTPException(status_code=404, detail="Hub not found or inactive")
    return hub


def capacity_metrics(hub_id: str) -> dict:
    get_hub(hub_id)
    items = [space for space in spaces.values() if space.hub_id == hub_id]
    total = len(items)
    usable = sum(s.status != ParkingStatus.UNAVAILABLE for s in items)
    occupied = sum(s.status == ParkingStatus.OCCUPIED for s in items)
    reserved = sum(s.status == ParkingStatus.RESERVED for s in items)
    # BR-CAP-02: Unavailable spaces leave the denominator; Reserved still consumes capacity.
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
    low = vehicle.battery_percent <= 25
    return {**vehicle.model_dump(), "battery_status": "Low Battery" if low else "Normal", "low_battery": low}


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.get("/api/v1/mobility/hubs")
def list_hubs(search: Optional[str] = Query(None, description="Search hub name or address"),
              sort_by_utilization: bool = False) -> list[dict]:
    result = []
    for hub in hubs.values():
        if not hub.active or (search and search.casefold() not in f"{hub.name} {hub.address}".casefold()):
            continue
        result.append({**hub.model_dump(), **capacity_metrics(hub.id)})
    if sort_by_utilization:
        result.sort(key=lambda item: item["effective_utilization_percent"] if item["effective_utilization_percent"] is not None else -1, reverse=True)
    return result


@app.get("/api/v1/mobility/hubs/{hub_id}")
def get_hub_detail(hub_id: str) -> dict:
    hub = get_hub(hub_id)
    return {**hub.model_dump(), **capacity_metrics(hub_id)}


@app.get("/api/v1/mobility/hubs/{hub_id}/vehicles")
def list_vehicles(hub_id: str, available_only: bool = False,
                  vehicle_type: Optional[VehicleType] = None,
                  status: Optional[VehicleStatus] = None) -> list[dict]:
    get_hub(hub_id)
    result = []
    for vehicle in vehicles.values():
        if vehicle.hub_id != hub_id:
            continue
        if available_only and not (vehicle.status == VehicleStatus.AVAILABLE and vehicle.battery_percent > 25):
            continue
        if vehicle_type and vehicle.type != vehicle_type:
            continue
        if status and vehicle.status != status:
            continue
        result.append(vehicle_payload(vehicle))
    return result


@app.get("/api/v1/mobility/vehicles/{vehicle_id}/availability")
def check_vehicle_availability(vehicle_id: str) -> dict:
    vehicle = vehicles.get(vehicle_id)
    if vehicle is None:
        raise HTTPException(status_code=404, detail="Vehicle not found")
    # P2 final conflict check: read-only, no reservation is created here.
    return {"vehicle_id": vehicle_id, "available": vehicle.status == VehicleStatus.AVAILABLE and vehicle.battery_percent > 25}


@app.get("/api/v1/mobility/hubs/{hub_id}/parking-spaces")
def list_parking_spaces(hub_id: str) -> dict:
    get_hub(hub_id)
    items = [s for s in spaces.values() if s.hub_id == hub_id]
    counts = {status.value: sum(s.status == status for s in items) for status in ParkingStatus}
    return {"hub_id": hub_id, "counts": counts, "capacity": capacity_metrics(hub_id),
            "spaces": [s.model_dump() for s in items]}


@app.get("/api/v1/mobility/hubs/{hub_id}/capacity")
def get_hub_capacity(hub_id: str) -> dict:
    return {"hub_id": hub_id, **capacity_metrics(hub_id)}


@app.patch("/api/v1/mobility/vehicles/{vehicle_id}/status")
def update_vehicle_status(vehicle_id: str, update: MaintenanceUpdate) -> dict:
    vehicle = vehicles.get(vehicle_id)
    if vehicle is None:
        raise HTTPException(status_code=404, detail="Vehicle not found")
    try:
        target = VehicleStatus(update.status)
    except ValueError:
        raise HTTPException(status_code=422, detail="Invalid vehicle status")
    allowed = ((vehicle.status == VehicleStatus.AVAILABLE and target == VehicleStatus.MAINTENANCE) or
               (vehicle.status == VehicleStatus.MAINTENANCE and target == VehicleStatus.AVAILABLE))
    if not allowed:
        raise HTTPException(status_code=409, detail=f"Cannot change vehicle status from {vehicle.status.value} to {target.value}")
    vehicle.status = target
    warning = "Low battery; vehicle is not rentable" if target == VehicleStatus.AVAILABLE and vehicle.battery_percent <= 25 else None
    return {"vehicle": vehicle_payload(vehicle), "warning": warning, "note": update.note}


@app.patch("/api/v1/mobility/parking-spaces/{space_id}/status")
def update_parking_status(space_id: str, update: MaintenanceUpdate) -> dict:
    space = spaces.get(space_id)
    if space is None:
        raise HTTPException(status_code=404, detail="Parking space not found")
    try:
        target = ParkingStatus(update.status)
    except ValueError:
        raise HTTPException(status_code=422, detail="Invalid parking status")
    if target == ParkingStatus.UNAVAILABLE:
        if space.status not in (ParkingStatus.AVAILABLE, ParkingStatus.UNAVAILABLE) or space.vehicle_id:
            raise HTTPException(status_code=409, detail="Only an empty space can be marked unavailable")
    elif target == ParkingStatus.AVAILABLE:
        if space.status != ParkingStatus.UNAVAILABLE:
            raise HTTPException(status_code=409, detail="Only an unavailable space can be restored")
    else:
        raise HTTPException(status_code=409, detail="P1 maintenance endpoint only supports Available/Unavailable transitions")
    space.status = target
    return {"space": space.model_dump(), "capacity": capacity_metrics(space.hub_id), "note": update.note}
