"""Validated HTTP input for this module."""

from pydantic import Field
from backend.shared.schemas import Input


class LoginInput(Input):
    identifier: str = Field(min_length=1, max_length=160)
    password: str = Field(min_length=1, max_length=128)


class RegisterInput(Input):
    email: str = Field(max_length=160)
    student_number: str = Field(max_length=12)
    name: str = Field(max_length=100)
    password: str = Field(min_length=8, max_length=128)


class BookingInput(Input):
    vehicle_id: str
    end_time: str
    start_time: str | None = None
    expected_vehicle_version: int | None = Field(default=None, ge=1)


class ReturnInput(Input):
    hub_id: str
    parking_space_id: str | None = None
    battery_percent: float | None = Field(default=None, ge=0, le=100)


class ParkingInput(Input):
    private_vehicle_id: str
    hub_id: str
    end_time: str
    start_time: str | None = None
    parking_space_id: str | None = None


class PrivateInput(Input):
    plate_or_label: str = Field(min_length=1, max_length=80)
    battery_percent: float = Field(default=40, ge=0, le=100)
