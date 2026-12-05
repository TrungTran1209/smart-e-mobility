"""Business records owned by this module; no SQL or HTTP dependencies."""

from dataclasses import dataclass, field
from typing import Any


@dataclass
class Incident:
    id: str
    type: str
    severity: str
    title: str
    description: str
    first_seen_at: str
    last_seen_at: str
    escalation_at: str
    hub_id: str | None = None
    resource_type: str | None = None
    resource_id: str | None = None
    status: str = "NEW"
    owner_id: str | None = None
    occurrence_count: int = 1
    resolution_summary: str | None = None
    timeline: list[dict[str, Any]] = field(default_factory=list)


@dataclass
class Plan:
    id: str
    source_hub_id: str
    target_hub_id: str
    vehicle_ids: list[str]
    requested_quantity: int
    created_by: str
    created_at: str
    status: str = "PROPOSED"
    approved_by: str | None = None
    approved_at: str | None = None
    simulation_origin: dict[str, Any] | None = None
    origin_key: str | None = None


@dataclass
class TransferItem:
    id: str
    plan_id: str
    vehicle_id: str
    target_parking_space_id: str
    status: str = "PENDING"
    departed_at: str | None = None
    arrived_at: str | None = None
    note: str | None = None
