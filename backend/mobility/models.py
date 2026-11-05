"""P1 Mobility Hub & Vehicle domain models and enums."""

from enum import Enum
from typing import Optional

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

