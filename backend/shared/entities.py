"""Entity registry for database mapping and fixture reset."""

from backend.shared.models import Clock, Audit
from backend.mobility.models import Hub, Vehicle, Space
from backend.reservation.models import (
    User,
    AuthSession,
    PrivateVehicle,
    Booking,
    Rental,
    ParkingBooking,
)
from backend.charging.models import Point, ChargeRequest, ChargeSession
from backend.operations.models import Incident, Plan, TransferItem
from backend.simulation.models import Snapshot, SimulationRun

ENTITIES = (
    User,
    AuthSession,
    Clock,
    Hub,
    Space,
    Vehicle,
    PrivateVehicle,
    Booking,
    Rental,
    ParkingBooking,
    Point,
    ChargeRequest,
    ChargeSession,
    Incident,
    Plan,
    TransferItem,
    Audit,
    Snapshot,
    SimulationRun,
)
