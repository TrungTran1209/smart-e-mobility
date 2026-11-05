"""P1 Mobility integration adapter (live read-only + sync verification)."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timedelta
from typing import Any, Optional

from backend.mobility import repository as p1_repo
from backend.mobility import service as p1_service
from backend.mobility.models import ParkingStatus
from backend.shared.contracts import (
    SourceFreshnessInfo,
    SourceMode,
    SourceReadResult,
    SourceStatus,
    utc_iso,
    utc_now,
)
from config.settings import settings


def compute_canonical_hash(data: Any) -> str:
    """Deterministic SHA-256 checksum for snapshot and isolation verification."""
    encoded = json.dumps(data, sort_keys=True, separators=(",", ":"), default=str).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


class P1MobilityAdapter:
    """Adapter reading live state from backend.mobility without mutating P1 state."""

    def __init__(
        self,
        freshness_threshold_seconds: int = settings.source_freshness_seconds,
        simulated_age_seconds: float = 0.0,
        force_unavailable_error: Optional[str] = None,
    ) -> None:
        self.freshness_threshold_seconds = freshness_threshold_seconds
        self.simulated_age_seconds = simulated_age_seconds
        self.force_unavailable_error = force_unavailable_error

    def read_operational_state(self) -> SourceReadResult:
        now = utc_now()
        if self.force_unavailable_error:
            return SourceReadResult(
                freshness=SourceFreshnessInfo(
                    module="P1",
                    status=SourceStatus.UNAVAILABLE,
                    source_mode=SourceMode.LIVE_MODULE,
                    is_simulated_fixture=False,
                    error=self.force_unavailable_error,
                    integration_note="Live P1 Mobility module unreachable.",
                ),
                data=None,
                warnings=[f"P1 Mobility unavailable: {self.force_unavailable_error}"],
            )

        try:
            p1_repo.seed()
            hubs_payload: list[dict[str, Any]] = []
            vehicles_payload: list[dict[str, Any]] = []
            spaces_payload: list[dict[str, Any]] = []
            warnings: list[str] = []

            for hub in sorted(p1_repo.list_hubs(), key=lambda h: h.id):
                hub_spaces = sorted(p1_repo.list_spaces_by_hub(hub.id), key=lambda s: s.id)
                hub_vehicles = sorted(p1_repo.list_vehicles_by_hub(hub.id), key=lambda v: v.id)

                for sp in hub_spaces:
                    spaces_payload.append(sp.model_dump())
                for veh in hub_vehicles:
                    vehicles_payload.append(p1_service.vehicle_payload(veh))

                if hub.active:
                    metrics = p1_service.capacity_metrics(hub.id)
                else:
                    total = len(hub_spaces)
                    usable = sum(s.status != ParkingStatus.UNAVAILABLE for s in hub_spaces)
                    occupied = sum(s.status == ParkingStatus.OCCUPIED for s in hub_spaces)
                    reserved = sum(s.status == ParkingStatus.RESERVED for s in hub_spaces)
                    physical = round(occupied / usable * 100, 1) if usable else None
                    effective = round((occupied + reserved) / usable * 100, 1) if usable else None
                    metrics = {
                        "total_spaces": total,
                        "usable_capacity": usable,
                        "occupied": occupied,
                        "reserved": reserved,
                        "available": sum(s.status == ParkingStatus.AVAILABLE for s in hub_spaces),
                        "unavailable": total - usable,
                        "spaces_available_for_return": 0,
                        "physical_occupancy_percent": physical,
                        "effective_utilization_percent": effective,
                        "capacity_warning": False,
                        "capacity_status": "Inactive",
                    }

                if metrics["usable_capacity"] == 0 and hub.active:
                    warnings.append(
                        f"Hub {hub.id} ({hub.name}) is active with usable_capacity = 0; utilization is N/A."
                    )

                zone = settings.hub_zones.get(hub.id, "CAMPUS_GENERAL")
                hubs_payload.append({**hub.model_dump(), "zone": zone, **metrics})

            raw_data = {
                "hubs": hubs_payload,
                "vehicles": vehicles_payload,
                "parking_spaces": spaces_payload,
            }
            version_hash = compute_canonical_hash(raw_data)[:16]
            updated_dt: datetime = now - timedelta(seconds=self.simulated_age_seconds)
            is_stale = self.simulated_age_seconds > self.freshness_threshold_seconds

            return SourceReadResult(
                freshness=SourceFreshnessInfo(
                    module="P1",
                    status=SourceStatus.STALE if is_stale else SourceStatus.FRESH,
                    source_mode=SourceMode.LIVE_MODULE,
                    is_simulated_fixture=False,
                    updated_at=utc_iso(updated_dt),
                    age_seconds=round(self.simulated_age_seconds, 1),
                    version=f"p1-live-{version_hash}",
                    integration_note="Connected directly to P1 Mobility service & repository (read-only).",
                ),
                data=raw_data,
                warnings=warnings,
            )
        except Exception as exc:  # pragma: no cover - defensive fault isolation
            return SourceReadResult(
                freshness=SourceFreshnessInfo(
                    module="P1",
                    status=SourceStatus.UNAVAILABLE,
                    source_mode=SourceMode.LIVE_MODULE,
                    is_simulated_fixture=False,
                    error=str(exc),
                ),
                data=None,
                warnings=[f"Failed reading P1 Mobility state: {exc}"],
            )

    def verify_vehicle_transfer_sync(
        self, vehicle_id: str, source_hub_id: str, target_hub_id: str
    ) -> dict[str, Any]:
        """Verify vehicle relocation status against P1 without mutating P1 state."""
        p1_repo.seed()
        vehicle = p1_repo.get_vehicle(vehicle_id)
        if vehicle is None:
            return {
                "sync_status": "CONFLICT",
                "detail": f"P1 Sync Conflict: Vehicle {vehicle_id} does not exist in P1 inventory.",
            }

        target_hub = p1_repo.get_hub(target_hub_id)
        if target_hub is None or not target_hub.active:
            return {
                "sync_status": "CONFLICT",
                "detail": f"P1 Sync Conflict: Destination hub {target_hub_id} is missing or inactive in P1.",
            }

        # Case 1: P1 already reflects the new hub assignment
        if vehicle.hub_id == target_hub_id and vehicle.status.value == "Available":
            return {
                "sync_status": "SYNCED",
                "detail": f"P1 confirmed {vehicle_id} is Available at {target_hub_id}.",
            }

        # Case 2: Vehicle state changed concurrently in P1 (e.g., Reserved, In Use, Maintenance)
        if vehicle.status.value != "Available":
            return {
                "sync_status": "CONFLICT",
                "detail": (
                    f"P1 Sync Conflict: Vehicle {vehicle_id} changed status to "
                    f"'{vehicle.status.value}' in P1 and cannot complete transfer."
                ),
            }

        # Case 3: Vehicle moved to an unexpected hub in P1
        if vehicle.hub_id != source_hub_id:
            return {
                "sync_status": "CONFLICT",
                "detail": (
                    f"P1 Sync Conflict: Vehicle {vehicle_id} is located at '{vehicle.hub_id}' "
                    f"in P1 instead of expected source '{source_hub_id}'."
                ),
            }

        # Case 4: MVP Integration Gap (A-02) — P1 has no relocation PATCH endpoint yet
        return {
            "sync_status": "PENDING",
            "detail": (
                f"Integration Gap (A-02): Physical arrival of {vehicle_id} at {target_hub_id} "
                f"recorded in P4, but P1 hub_id update is PENDING because P1 does not yet expose "
                f"a vehicle relocation API."
            ),
        }

