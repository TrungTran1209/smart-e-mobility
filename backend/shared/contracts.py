"""Shared cross-domain read-only contracts and freshness metadata."""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Optional, Protocol

from pydantic import BaseModel, Field


def utc_now() -> datetime:
    """Return timezone-aware UTC timestamp."""
    return datetime.now(timezone.utc)


def utc_iso(dt: Optional[datetime] = None) -> str:
    """Return ISO-8601 string in UTC."""
    target = dt or utc_now()
    if target.tzinfo is None:
        target = target.replace(tzinfo=timezone.utc)
    return target.isoformat()


class SourceStatus(str, Enum):
    FRESH = "FRESH"
    STALE = "STALE"
    UNAVAILABLE = "UNAVAILABLE"


class SourceMode(str, Enum):
    LIVE_MODULE = "LIVE_MODULE"
    MVP_SEED_FIXTURE = "MVP_SEED_FIXTURE"


class SourceFreshnessInfo(BaseModel):
    module: str
    status: SourceStatus
    source_mode: SourceMode
    is_simulated_fixture: bool = False
    updated_at: Optional[str] = None
    age_seconds: Optional[float] = None
    version: Optional[str] = None
    error: Optional[str] = None
    integration_note: Optional[str] = None


class SourceReadResult(BaseModel):
    freshness: SourceFreshnessInfo
    data: Optional[dict[str, Any]] = None
    warnings: list[str] = Field(default_factory=list)


class P1MobilityPort(Protocol):
    """Read-only + controlled sync verification contract with P1 Mobility."""

    def read_operational_state(self) -> SourceReadResult: ...

    def verify_vehicle_transfer_sync(
        self, vehicle_id: str, source_hub_id: str, target_hub_id: str
    ) -> dict[str, Any]: ...


class P2DemandPort(Protocol):
    """Read-only contract with P2 Reservation & Student demand signals."""

    def read_demand_signals(self, horizon_minutes: int = 60) -> SourceReadResult: ...


class P3ChargingPort(Protocol):
    """Read-only contract with P3 Charging points, sessions, and priority queue."""

    def read_charging_telemetry(self) -> SourceReadResult: ...

