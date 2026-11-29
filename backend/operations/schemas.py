"""Validated HTTP input for this module."""

from typing import Literal
from pydantic import Field
from backend.shared.schemas import Input


class IncidentInput(Input):
    type: Literal[
        "VEHICLE_FAILURE", "CHARGER_FAILURE", "HUB_OVER_CAPACITY", "VEHICLE_SHORTAGE", "OTHER"
    ]
    severity: Literal["LOW", "MEDIUM", "HIGH", "CRITICAL"]
    title: str = Field(min_length=1, max_length=160)
    description: str = Field(min_length=1, max_length=2000)
    hub_id: str | None = None
    resource_type: str | None = None
    resource_id: str | None = None


class StudentIncidentInput(Input):
    type: Literal["VEHICLE_FAILURE", "CHARGER_FAILURE", "OTHER"]
    title: str = Field(min_length=1, max_length=160)
    description: str = Field(min_length=1, max_length=2000)
    hub_id: str | None = None
    resource_type: str | None = None
    resource_id: str | None = None


class IncidentAction(Input):
    action: Literal["acknowledge", "assign", "start_investigation", "resolve", "close", "add_note"]
    owner_id: str | None = None
    note: str | None = None
    resolution_summary: str | None = None


class PlanInput(Input):
    source_hub_id: str
    target_hub_id: str
    vehicle_ids: list[str]


class PlanAction(Input):
    action: Literal["approve", "reject", "dispatch", "cancel"]


class TransferInput(Input):
    status: Literal["DISPATCHED", "BLOCKED", "ARRIVED"]
    note: str | None = None


class AnalysisInput(Input):
    horizon_minutes: float = Field(default=60, gt=0)
