"""Composition of business services, clock reconciliation and reproducible Demo Lab."""

from dataclasses import dataclass
from datetime import timedelta
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
import time

from backend.reservation.models import Booking, ParkingBooking, User
from backend.charging.models import ChargeRequest, ChargeSession
from backend.shared.models import Clock
from backend.mobility.models import Hub, Vehicle
from backend.operations.models import Incident
from backend.shared.ports import TransactionManager, Passwords
from backend.shared.rules import iso, parse, utcnow, require, DomainError
from backend.reservation.auth import AuthService
from backend.mobility.service import MobilityService
from backend.reservation.service import ReservationService
from backend.charging.service import ChargingService
from backend.operations.service import OperationsService
from backend.simulation.service import SimulationService
from backend.shared.common import DemoCoordinator, get, staff, audit
from backend.shared.seed import seed_accounts, seed_campus


@dataclass(frozen=True)
class CampusSettings:
    demo_enabled: bool = True
    worker_enabled: bool = True


class CampusApplication:
    def __init__(self, db: TransactionManager, passwords: Passwords, settings=None):
        self.db, self.passwords = db, passwords
        self.settings = settings or CampusSettings()
        self.coordinator = DemoCoordinator()
        self.dummy_password_hash = passwords.hash("unused-dummy-password")
        self.auth = AuthService(self, passwords)
        self.mobility = MobilityService(self)
        self.reservation = ReservationService(self)
        self.charging = ChargingService(self)
        self.operations = OperationsService(self)
        self.simulation = SimulationService(self)

    def initialize(self):
        with self.db.write() as tx:
            seed_accounts(tx, self.passwords)
            empty = not tx.repo(Hub).list()
            seed_campus(tx)
            if empty:
                self.charging.ensure_low_battery(tx, get(tx, Vehicle, "EV-002"))
                for vehicle in tx.repo(Vehicle).list():
                    vehicle.version = 1
                    tx.repo(Vehicle).save(vehicle)
            clock = get(tx, Clock, "campus")
            if clock.processed_at is None:
                clock.processed_at = iso(tx.now)
                tx.repo(Clock).save(clock)

    def command(self, function, internal=False):
        with self.coordinator.command(internal):
            with self.db.write() as tx:
                self.reconcile(tx, tx.now)
                return function(tx)

    def reconcile(self, tx, until):
        clock = get(tx, Clock, "campus")
        cursor = parse(clock.processed_at) if clock.processed_at else until
        events = []
        while cursor < until:
            # Jump between actual boundaries rather than scanning every minute
            # of downtime. Battery progress is linear between these events.
            times = [until]
            for session in tx.repo(ChargeSession).list(status="ACTIVE"):
                end = parse(session.estimated_end_time)
                if end > cursor:
                    times.append(end)
            for row in (
                tx.repo(Booking).list(status="RESERVED")
                + tx.repo(ParkingBooking).list(status="RESERVED")
                + tx.repo(ChargeRequest).list(status="SCHEDULED")
            ):
                for name in ("start_time", "end_time", "pickup_deadline"):
                    value = getattr(row, name, None)
                    if value and parse(value) > cursor:
                        times.append(parse(value))
            for request in tx.repo(ChargeRequest).list(status="QUEUED"):
                promotion = parse(request.queued_at) + timedelta(minutes=45)
                if promotion > cursor:
                    times.append(promotion)
                if request.end_time and parse(request.end_time) > cursor:
                    times.append(parse(request.end_time))
            for incident in tx.repo(Incident).list():
                if (
                    incident.status not in {"CLOSED", "RESOLVED"}
                    and incident.severity != "CRITICAL"
                    and parse(incident.escalation_at) > cursor
                ):
                    times.append(parse(incident.escalation_at))
            tx.previous_time = cursor
            tx.now = min(times)
            self.charging.tick(tx, events)
            self.operations.escalate(tx, events)
            cursor = tx.now
        tx.now = until
        clock.processed_at = iso(until)
        tx.repo(Clock).save(clock)
        return events

    def clock_state(self, tx):
        clock = get(tx, Clock, "campus")
        return {
            "current_time": iso(tx.now),
            "offset_minutes": clock.offset_minutes,
            "demo_enabled": self.settings.demo_enabled,
        }

    def demo_guard(self, actor):
        require(self.settings.demo_enabled, "Không tìm thấy chức năng.", "NOT_FOUND", 404)
        staff(actor)

    def advance(self, actor, minutes):
        self.demo_guard(actor)
        with self.coordinator.exclusive():
            with self.db.write() as tx:
                before = tx.now
                target = before + timedelta(minutes=minutes)
                clock = get(tx, Clock, "campus")
                clock.offset_minutes += minutes
                tx.repo(Clock).save(clock)
                events = self.reconcile(tx, target)
                summary = {
                    "expired_vehicle_reservations": sum(
                        e["type"] == "VEHICLE_RESERVATION_EXPIRED" for e in events
                    ),
                    "expired_parking_reservations": sum(
                        e["type"] == "PARKING_RESERVATION_EXPIRED" for e in events
                    ),
                    "cancelled_charging_schedules": sum(
                        e["type"] == "SCHEDULE_EXPIRED" for e in events
                    ),
                    "progressed_sessions": len(
                        {e["entity_id"] for e in events if e["type"] == "SESSION_PROGRESSED"}
                    ),
                    "completed_sessions": sum(e["type"] == "SESSION_COMPLETED" for e in events),
                    "started_sessions": sum(e["type"] == "SESSION_STARTED" for e in events),
                    "starvation_promotions": sum(
                        e["type"] == "STARVATION_PROMOTED" for e in events
                    ),
                }
                # Coalesce progress events while preserving actual transition timestamps.
                latest = {e["entity_id"]: e for e in events if e["type"] == "SESSION_PROGRESSED"}
                events = [e for e in events if e["type"] != "SESSION_PROGRESSED"] + list(
                    latest.values()
                )
                events.sort(key=lambda e: e["at"])
                audit(
                    tx,
                    actor,
                    "DEMO_ADVANCE",
                    clock,
                    {"current_time": iso(before)},
                    {"current_time": iso(target), "summary": summary},
                )
                return {
                    "previous_time": iso(before),
                    "processed_until": iso(target),
                    "clock": self.clock_state(tx),
                    "summary": summary,
                    "events": events,
                }

    def reset(self, actor):
        self.demo_guard(actor)
        with self.coordinator.exclusive():
            with self.db.write() as tx:
                before = self.clock_state(tx)
                tx.clear_business_data()
                clock = get(tx, Clock, "campus")
                clock.offset_minutes, clock.processed_at = 0, iso(utcnow())
                tx.now = parse(clock.processed_at)
                tx.repo(Clock).save(clock)
                seed_campus(tx)
                self.charging.ensure_low_battery(tx, get(tx, Vehicle, "EV-002"))
                for vehicle in tx.repo(Vehicle).list():
                    vehicle.version = 1
                    tx.repo(Vehicle).save(vehicle)
                audit(tx, actor, "DEMO_RESET", clock, before, self.clock_state(tx))
                return {
                    "reset_at": iso(tx.now),
                    "clock": self.clock_state(tx),
                    "fixture_name": "campus-v2",
                    "cleared_entities": [
                        "bookings",
                        "rentals",
                        "charging",
                        "incidents",
                        "plans",
                        "simulations",
                    ],
                    "audit_preserved": True,
                    "accounts_preserved": True,
                }

    def race(self, actor, vehicle_id):
        self.demo_guard(actor)
        with self.coordinator.exclusive():
            with self.db.read() as tx:
                vehicle = get(tx, Vehicle, vehicle_id)
                students = [get(tx, User, uid) for uid in ["STU-01", "STU-02"]]
                require(
                    self.mobility.rentable(
                        tx, vehicle, iso(tx.now), iso(tx.now + timedelta(minutes=60))
                    )
                    and not any(
                        b.status in {"RESERVED", "PICKED_UP"}
                        for person in students
                        for b in tx.repo(Booking).list(student_id=person.id)
                    ),
                    "Cần xe trống đủ 60 phút và hai Student mẫu chưa có chuyến/đơn đang hoạt động.",
                    "DEMO_PRECONDITION_FAILED",
                )
                version, start, end = (
                    vehicle.version,
                    iso(tx.now),
                    iso(tx.now + timedelta(minutes=60)),
                )
                original = {b.id for b in tx.repo(Booking).list(vehicle_id=vehicle_id)}
            barrier = Barrier(2)

            def attempt(person):
                barrier.wait(timeout=10)
                before = time.perf_counter()
                try:
                    result = self.command(
                        lambda tx: self.reservation.create(
                            tx, person, vehicle_id, end, start, version
                        ),
                        internal=True,
                    )
                    status, reservation_id, message = (
                        200,
                        result["reservation"]["id"],
                        "Đặt xe thành công.",
                    )
                except DomainError as exc:
                    if exc.status != 409:
                        raise
                    status, reservation_id, message = 409, None, exc.message
                return {
                    "student_id": person.id,
                    "status_code": status,
                    "latency_ms": round((time.perf_counter() - before) * 1000, 2),
                    "reservation_id": reservation_id,
                    "message": message,
                    "redirect": None,
                }

            with ThreadPoolExecutor(max_workers=2) as pool:
                attempts = list(pool.map(attempt, students))
            with self.db.read() as tx:
                final = get(tx, Vehicle, vehicle_id)
                added = [
                    b for b in tx.repo(Booking).list(vehicle_id=vehicle_id) if b.id not in original
                ]
                for row in attempts:
                    if row["status_code"] == 409:
                        row["redirect"] = self.mobility.alternatives(tx, final.hub_id, "pickup")
                invariant = (
                    sorted(a["status_code"] for a in attempts) == [200, 409]
                    and len(added) == 1
                    and final.version == version + 1
                )
                return {
                    "vehicle_id": vehicle_id,
                    "initial_version": version,
                    "final_vehicle": self.mobility.vehicle(tx, final),
                    "attempts": attempts,
                    "invariant_passed": invariant,
                    "mechanism": "Hai kết nối độc lập; SQLite BEGIN IMMEDIATE và recheck/version trong transaction.",
                }
