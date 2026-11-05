"""P1 Mobility in-memory repository and seed loader."""

import json
from pathlib import Path
from typing import Optional

from backend.mobility.models import Hub, ParkingSpace, Vehicle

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


# Load demo seed on module initialization
seed()


def get_hub(hub_id: str) -> Optional[Hub]:
    return hubs.get(hub_id)


def get_vehicle(vehicle_id: str) -> Optional[Vehicle]:
    return vehicles.get(vehicle_id)


def get_space(space_id: str) -> Optional[ParkingSpace]:
    return spaces.get(space_id)


def list_hubs() -> list[Hub]:
    return list(hubs.values())


def list_spaces_by_hub(hub_id: str) -> list[ParkingSpace]:
    return [s for s in spaces.values() if s.hub_id == hub_id]


def list_vehicles_by_hub(hub_id: str) -> list[Vehicle]:
    return [v for v in vehicles.values() if v.hub_id == hub_id]

