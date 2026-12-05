"""Validated HTTP input for this module."""

from pydantic import BaseModel, ConfigDict, Field


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class AdvanceInput(Input):
    minutes: int = Field(gt=0, le=1440)


class RaceInput(Input):
    vehicle_id: str
