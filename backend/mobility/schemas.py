"""Validated HTTP input for this module."""

from typing import Literal
from pydantic import Field
from backend.shared.schemas import Input


class MaintenanceInput(Input):
    status: Literal["Available", "Maintenance", "Unavailable"]
    reason: str = Field(min_length=1, max_length=500)
