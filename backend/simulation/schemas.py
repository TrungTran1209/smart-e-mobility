"""Pydantic v2 request and response schemas for P4 What-if Simulation."""

from __future__ import annotations

from typing import Any, Optional

from pydantic import BaseModel, Field, model_validator

from backend.simulation.orm_models import ScenarioType


class SimulationParametersInput(BaseModel):
    demand_increase_pct: float = Field(default=0.0, ge=-90.0, le=500.0)
    charging_demand_increase_pct: float = Field(default=0.0, ge=-90.0, le=500.0)
    vehicle_failures: int = Field(default=0, ge=0, le=100)
    charger_failures: int = Field(default=0, ge=0, le=50)
    unavailable_parking_spaces: int = Field(default=0, ge=0, le=100)
    clustering_inflow_vehicles: int = Field(default=0, ge=0, le=100)
    inject_engine_error: bool = Field(
        default=False,
        description="Controlled diagnostic flag used only in automated failure-isolation tests.",
    )

    model_config = {"extra": "forbid"}


class SimulationCreateRequest(BaseModel):
    name: str = Field(min_length=3, max_length=255)
    scenario_type: ScenarioType
    description: Optional[str] = Field(default=None, max_length=1000)
    target_hub_ids: list[str] = Field(default_factory=list)
    start_offset_minutes: int = Field(default=0, ge=0, le=240)
    duration_minutes: int = Field(default=60, ge=5, le=360)
    horizon_minutes: int = Field(default=120, ge=15, le=360)
    step_minutes: int = Field(default=5, ge=1, le=60)
    parameters: SimulationParametersInput = Field(default_factory=SimulationParametersInput)
    snapshot_id: Optional[str] = Field(
        default=None,
        description="Optional existing immutable snapshot ID to compare runs on identical baseline.",
    )
    defer_execution: bool = Field(
        default=False,
        description="When True, leaves run in QUEUED state until started or cancelled.",
    )

    @model_validator(mode="after")
    def validate_temporal_bounds(self) -> SimulationCreateRequest:
        if self.step_minutes > self.horizon_minutes:
            raise ValueError("step_minutes cannot exceed horizon_minutes.")
        if self.start_offset_minutes >= self.horizon_minutes:
            raise ValueError("start_offset_minutes must be smaller than horizon_minutes.")
        return self


class SimulationCancelRequest(BaseModel):
    reason: str = Field(default="Cancelled by operator.", min_length=3, max_length=500)


class SimulationDecisionCreateRequest(BaseModel):
    decision_type: str = Field(
        default="RECORD_ASSESSMENT",
        min_length=3,
        max_length=48,
        description="RECORD_ASSESSMENT | ADOPT_MITIGATION | DEFER_ACTION",
    )
    decision_note: str = Field(min_length=3, max_length=2000)
    selected_recommendation_id: Optional[str] = None


class CreatePlanFromRecommendationRequest(BaseModel):
    name: Optional[str] = Field(default=None, max_length=255)
    reason: str = Field(
        default="Created draft redistribution plan from What-if simulation recommendation.",
        min_length=3,
        max_length=1000,
    )


class ScenarioTemplateDTO(BaseModel):
    template_id: str
    scenario_type: ScenarioType
    name: str
    description: str
    default_target_hub_ids: list[str]
    start_offset_minutes: int
    duration_minutes: int
    horizon_minutes: int
    step_minutes: int
    parameters: dict[str, Any]

