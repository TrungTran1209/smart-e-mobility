"""Business records owned by this module; no SQL or HTTP dependencies."""

from dataclasses import dataclass


@dataclass
class Hub:
    id: str
    name: str
    address: str
    latitude: float
    longitude: float
    active: bool = True
    new_requests_per_hour: float = 1
    returns_per_hour: float = 1


@dataclass
class Vehicle:
    id: str
    type: str
    hub_id: str | None
    parking_space_id: str | None
    battery_percent: float
    status: str = "Available"
    version: int = 1


@dataclass
class Space:
    id: str
    hub_id: str
    status: str = "Available"
    vehicle_kind: str | None = None
    vehicle_id: str | None = None
