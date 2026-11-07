"""P1 Mobility Hub and Vehicle REST API entrypoint."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.mobility import repository, service
from backend.mobility.models import (
    Hub,
    MaintenanceUpdate,
    ParkingSpace,
    ParkingStatus,
    Vehicle,
    VehicleStatus,
    VehicleType,
)
from backend.mobility.repository import get_hub, hubs, seed, spaces, vehicles
from backend.mobility.router import router
from backend.mobility.service import capacity_metrics, vehicle_payload

app = FastAPI(title="Smart E-Mobility — Mobility API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["GET", "PATCH"],
    allow_headers=["Content-Type", "X-Actor-Id", "X-Actor-Name", "X-Actor-Role"],
)

app.include_router(router)


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


__all__ = [
    "app",
    "hubs",
    "spaces",
    "vehicles",
    "seed",
    "get_hub",
    "capacity_metrics",
    "vehicle_payload",
    "VehicleType",
    "VehicleStatus",
    "ParkingStatus",
    "Hub",
    "Vehicle",
    "ParkingSpace",
    "MaintenanceUpdate",
]
