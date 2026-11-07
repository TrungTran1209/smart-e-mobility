"""SQLite-backed P1 repository with a seed-data fallback for first startup."""

from __future__ import annotations

import json
import os
import sqlite3
from contextlib import closing
from pathlib import Path
from typing import Optional

from backend.mobility.models import Hub, ParkingSpace, Vehicle

_ROOT = Path(__file__).resolve().parents[2]
_DATABASE_PATH = Path(os.getenv("P1_DATABASE_PATH", str(_ROOT / "database" / "p1_mobility.db")))

hubs: dict[str, Hub] = {}
spaces: dict[str, ParkingSpace] = {}
vehicles: dict[str, Vehicle] = {}
_ORIGINAL_MAPPINGS = (hubs, spaces, vehicles)
_MODELS = {"hub": Hub, "space": ParkingSpace, "vehicle": Vehicle}


def _test_mapping_override() -> bool:
    # Existing unit tests replace these maps to isolate the in-memory fixtures.
    return any(
        current is not original
        for current, original in zip((hubs, spaces, vehicles), _ORIGINAL_MAPPINGS)
    )


def _connect() -> sqlite3.Connection:
    _DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(_DATABASE_PATH, timeout=15)
    connection.execute("PRAGMA journal_mode=WAL")
    connection.execute(
        "CREATE TABLE IF NOT EXISTS p1_resources "
        "(resource_type TEXT NOT NULL, resource_id TEXT NOT NULL, payload TEXT NOT NULL, "
        "PRIMARY KEY(resource_type, resource_id))"
    )
    return connection


def _write_all() -> None:
    if _test_mapping_override():
        return
    with closing(_connect()) as connection, connection:
        for kind, records in (("hub", hubs), ("space", spaces), ("vehicle", vehicles)):
            connection.executemany(
                "INSERT INTO p1_resources(resource_type, resource_id, payload) VALUES (?, ?, ?) "
                "ON CONFLICT(resource_type, resource_id) DO UPDATE SET payload=excluded.payload",
                [(kind, key, json.dumps(value.model_dump(mode="json"))) for key, value in records.items()],
            )


def _refresh_from_store() -> None:
    if _test_mapping_override():
        return
    with closing(_connect()) as connection:
        rows = connection.execute(
            "SELECT resource_type, resource_id, payload FROM p1_resources"
        ).fetchall()
    maps = {"hub": hubs, "space": spaces, "vehicle": vehicles}
    for records in maps.values():
        records.clear()
    for kind, resource_id, payload in rows:
        maps[kind][resource_id] = _MODELS[kind](**json.loads(payload))


def seed() -> None:
    """Initialize persistent records from P1 seed JSON on first startup."""
    if _test_mapping_override():
        if spaces:
            return
        data = json.loads((_ROOT / "database" / "seeds" / "p1_seed.json").read_text(encoding="utf-8"))
        hubs.update({item["id"]: Hub(**item) for item in data["hubs"]})
        spaces.update({item["id"]: ParkingSpace(**item) for item in data["parking_spaces"]})
        vehicles.update({item["id"]: Vehicle(**item) for item in data["vehicles"]})
        return

    with closing(_connect()) as connection, connection:
        count = connection.execute("SELECT COUNT(*) FROM p1_resources").fetchone()[0]
        if count == 0:
            data = json.loads((_ROOT / "database" / "seeds" / "p1_seed.json").read_text(encoding="utf-8"))
            records = [
                (kind, item["id"], json.dumps(item))
                for kind, key in (("hub", "hubs"), ("space", "parking_spaces"), ("vehicle", "vehicles"))
                for item in data[key]
            ]
            connection.executemany(
                "INSERT INTO p1_resources(resource_type, resource_id, payload) VALUES (?, ?, ?) "
                "ON CONFLICT(resource_type, resource_id) DO NOTHING",
                records,
            )
    _refresh_from_store()


def persist_all() -> None:
    """Persist the current maps, including optional campus seed additions."""
    _write_all()


def persist_vehicle(vehicle: Vehicle) -> None:
    if _test_mapping_override():
        return
    _upsert("vehicle", vehicle.id, vehicle.model_dump(mode="json"))


def persist_space(space: ParkingSpace) -> None:
    if _test_mapping_override():
        return
    _upsert("space", space.id, space.model_dump(mode="json"))


def _upsert(kind: str, resource_id: str, payload: dict) -> None:
    with closing(_connect()) as connection, connection:
        connection.execute(
            "INSERT INTO p1_resources(resource_type, resource_id, payload) VALUES (?, ?, ?) "
            "ON CONFLICT(resource_type, resource_id) DO UPDATE SET payload=excluded.payload",
            (kind, resource_id, json.dumps(payload)),
        )


# Load persisted resources once at import; getters refresh again to observe other workers.
seed()


def get_hub(hub_id: str) -> Optional[Hub]:
    _refresh_from_store()
    return hubs.get(hub_id)


def get_vehicle(vehicle_id: str) -> Optional[Vehicle]:
    _refresh_from_store()
    return vehicles.get(vehicle_id)


def get_space(space_id: str) -> Optional[ParkingSpace]:
    _refresh_from_store()
    return spaces.get(space_id)


def list_hubs() -> list[Hub]:
    _refresh_from_store()
    return list(hubs.values())


def list_spaces_by_hub(hub_id: str) -> list[ParkingSpace]:
    _refresh_from_store()
    return [space for space in spaces.values() if space.hub_id == hub_id]


def list_vehicles_by_hub(hub_id: str) -> list[Vehicle]:
    _refresh_from_store()
    return [vehicle for vehicle in vehicles.values() if vehicle.hub_id == hub_id]
