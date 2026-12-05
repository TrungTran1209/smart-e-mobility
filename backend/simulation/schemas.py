"""Validated HTTP input for this module."""

from typing import Any, Literal
from pydantic import Field
from backend.shared.schemas import Input


class SimulationInput(Input):
    scenario_type: Literal[
        "DEMAND_SURGE",
        "HUB_CAPACITY_STRESS",
        "CHARGING_DEMAND_SURGE",
        "CHARGER_FAILURE",
        "VEHICLE_CLUSTERING",
    ]
    target_hub_id: str
    horizon_minutes: float = Field(default=120, gt=0)
    step_minutes: float = Field(default=5, gt=0)
    snapshot_id: str | None = None
    parameters: dict[str, Any] = Field(default_factory=dict)
