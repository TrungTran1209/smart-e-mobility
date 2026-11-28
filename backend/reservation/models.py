"""Business records owned by this module; no SQL or HTTP dependencies."""

from dataclasses import dataclass


@dataclass
class User:
    id: str
    email: str
    student_number: str
    name: str
    password_hash: str
    role: str = "STUDENT"
    active: bool = True


@dataclass
class AuthSession:
    id: str
    user_id: str
    expires_at: str
    created_at: str


@dataclass
class PrivateVehicle:
    id: str
    student_id: str
    plate_or_label: str
    battery_percent: float = 40


@dataclass
class Booking:
    id: str
    student_id: str
    vehicle_id: str
    hub_id: str
    start_time: str
    end_time: str
    pickup_deadline: str
    status: str = "RESERVED"
    rental_session_id: str | None = None


@dataclass
class Rental:
    id: str
    reservation_id: str
    student_id: str
    vehicle_id: str
    start_hub_id: str
    started_at: str
    status: str = "ACTIVE"
    end_hub_id: str | None = None
    ended_at: str | None = None
    duration_minutes: float | None = None


@dataclass
class ParkingBooking:
    id: str
    student_id: str
    private_vehicle_id: str
    hub_id: str
    parking_space_id: str
    start_time: str
    end_time: str
    pickup_deadline: str
    status: str = "RESERVED"
    checked_in_at: str | None = None
    checked_out_at: str | None = None
