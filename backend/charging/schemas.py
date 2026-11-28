"""Validated HTTP input for this module."""

from typing import Literal
from pydantic import Field
from backend.shared.schemas import Input
from backend.reservation.schemas import ParkingInput


class InstantInput(Input):
    vehicle_type: Literal["SHARED", "PRIVATE"]
    vehicle_id: str
    hub_id: str
    rental_session_id: str | None = None
    parking_reservation_id: str | None = None
    parking_space_id: str | None = None
    battery_percent: float | None = Field(default=None, ge=0, le=100)


class ScheduledInput(ParkingInput):
    expected_battery_percent: float = Field(ge=0, lt=100)
    charging_point_id: str | None = None


class CheckInInput(Input):
    battery_percent: float | None = Field(default=None, ge=0, le=100)


class PriorityInput(Input):
    operator_override: bool


class PointInput(Input):
    status: Literal["Available", "Faulty"]
