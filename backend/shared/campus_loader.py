"""Optional campus demo loader for the unified application entrypoint.

Registers additional campus hubs/spaces/vehicles into P1's in-memory repository
using P1's own domain models without modifying P1 source files or p1_seed.json.
"""

from __future__ import annotations

import json
from pathlib import Path

from backend.mobility import repository as p1_repo
from backend.mobility.models import Hub, ParkingSpace, Vehicle


def load_campus_demo_extension() -> bool:
    """Load extra VNU-HCM campus hubs into P1 repository if not already loaded."""
    p1_repo.seed()
    if "HUB_CAMPUS_EAST" in p1_repo.hubs:
        return False

    ext_path = (
        Path(__file__).resolve().parents[2]
        / "database"
        / "seeds"
        / "p4_campus_extension_seed.json"
    )
    if not ext_path.exists():
        return False

    data = json.loads(ext_path.read_text(encoding="utf-8"))
    for hub_item in data.get("hubs", []):
        p1_repo.hubs[hub_item["id"]] = Hub(**hub_item)
    for space_item in data.get("parking_spaces", []):
        p1_repo.spaces[space_item["id"]] = ParkingSpace(**space_item)
    for vehicle_item in data.get("vehicles", []):
        p1_repo.vehicles[vehicle_item["id"]] = Vehicle(**vehicle_item)
    p1_repo.persist_all()
    return True

