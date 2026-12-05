"""Business records owned by this module; no SQL or HTTP dependencies."""

from dataclasses import dataclass


@dataclass
class Point:
    id: str
    hub_id: str
    status: str = "Available"


@dataclass
class ChargeRequest:
    id: str
    hub_id: str
    vehicle_type: str
    vehicle_id: str
    context: str
    status: str
    student_id: str | None = None
    rental_session_id: str | None = None
    parking_reservation_id: str | None = None
    charging_point_id: str | None = None
    start_time: str | None = None
    end_time: str | None = None
    pickup_deadline: str | None = None
    expected_battery_percent: float | None = None
    queued_at: str | None = None
    operator_override: bool = False
    is_interrupted: bool = False
    message: str | None = None


@dataclass
class ChargeSession:
    id: str
    request_id: str
    charging_point_id: str
    vehicle_type: str
    vehicle_id: str
    hub_id: str
    started_at: str
    progressed_at: str
    initial_battery_percent: float
    current_battery_percent: float
    estimated_end_time: str
    status: str = "ACTIVE"
    ended_at: str | None = None
    stop_reason: str | None = None
