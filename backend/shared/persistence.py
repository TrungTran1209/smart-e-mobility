"""SQLAlchemy Core adapter. All dialect-specific behavior is isolated in WritePolicy.

SQLite is the verified backend. PostgreSQL support is an extension point, not a claim
of tested compatibility: supply a driver, review migration/constraints and run tests.
"""

import types
import copy
from contextlib import contextmanager
from dataclasses import asdict, fields
from datetime import timedelta
from pathlib import Path
from typing import Any, get_args, get_type_hints

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    Column,
    Float,
    ForeignKey,
    Integer,
    MetaData,
    String,
    Table,
    UniqueConstraint,
    create_engine,
    event,
    select,
)
from sqlalchemy.exc import IntegrityError, OperationalError
from sqlalchemy.pool import StaticPool

from backend.shared.models import Audit, Clock
from backend.reservation.models import (
    AuthSession,
    Booking,
    ParkingBooking,
    PrivateVehicle,
    Rental,
    User,
)
from backend.charging.models import ChargeRequest, ChargeSession, Point
from backend.shared.entities import ENTITIES
from backend.mobility.models import Hub, Space, Vehicle
from backend.operations.models import Incident, Plan, TransferItem
from backend.simulation.models import SimulationRun, Snapshot
from backend.shared.rules import DomainError, require, utcnow

metadata = MetaData()
TABLE_NAMES = {
    t: name
    for t, name in zip(
        ENTITIES,
        (
            "users",
            "auth_sessions",
            "campus_clock",
            "hubs",
            "parking_spaces",
            "vehicles",
            "private_vehicles",
            "vehicle_bookings",
            "rentals",
            "parking_bookings",
            "charging_points",
            "charging_requests",
            "charging_sessions",
            "incidents",
            "redistribution_plans",
            "transfer_items",
            "audit_logs",
            "snapshots",
            "simulation_runs",
        ),
    )
}
FOREIGN_KEYS = {
    (AuthSession, "user_id"): "users.id",
    (Vehicle, "hub_id"): "hubs.id",
    (Vehicle, "parking_space_id"): "parking_spaces.id",
    (Space, "hub_id"): "hubs.id",
    (PrivateVehicle, "student_id"): "users.id",
    (Booking, "student_id"): "users.id",
    (Booking, "vehicle_id"): "vehicles.id",
    (Booking, "hub_id"): "hubs.id",
    (Rental, "reservation_id"): "vehicle_bookings.id",
    (Rental, "student_id"): "users.id",
    (Rental, "vehicle_id"): "vehicles.id",
    (ParkingBooking, "student_id"): "users.id",
    (ParkingBooking, "private_vehicle_id"): "private_vehicles.id",
    (ParkingBooking, "hub_id"): "hubs.id",
    (ParkingBooking, "parking_space_id"): "parking_spaces.id",
    (Point, "hub_id"): "hubs.id",
    (ChargeRequest, "hub_id"): "hubs.id",
    (ChargeRequest, "student_id"): "users.id",
    (ChargeRequest, "parking_reservation_id"): "parking_bookings.id",
    (ChargeRequest, "rental_session_id"): "rentals.id",
    (ChargeRequest, "charging_point_id"): "charging_points.id",
    (ChargeSession, "request_id"): "charging_requests.id",
    (ChargeSession, "charging_point_id"): "charging_points.id",
    (Plan, "source_hub_id"): "hubs.id",
    (Plan, "target_hub_id"): "hubs.id",
    (Plan, "created_by"): "users.id",
    (TransferItem, "plan_id"): "redistribution_plans.id",
    (TransferItem, "vehicle_id"): "vehicles.id",
    (TransferItem, "target_parking_space_id"): "parking_spaces.id",
    (SimulationRun, "snapshot_id"): "snapshots.id",
}
STATUS_CHECKS = {
    User: {"role": ["STUDENT", "OPERATOR", "SUPERVISOR"]},
    Vehicle: {
        "status": ["Available", "Reserved", "In Use", "Charging", "Maintenance"],
        "type": ["BIKE", "MOTORBIKE"],
    },
    Space: {"status": ["Available", "Reserved", "Occupied", "Unavailable"]},
    Point: {"status": ["Available", "In use", "Faulty"]},
    Booking: {"status": ["RESERVED", "PICKED_UP", "COMPLETED", "CANCELLED", "EXPIRED"]},
    Rental: {"status": ["ACTIVE", "COMPLETED"]},
    ParkingBooking: {"status": ["RESERVED", "CHECKED_IN", "COMPLETED", "CANCELLED", "EXPIRED"]},
    ChargeRequest: {
        "status": ["SCHEDULED", "QUEUED", "ACTIVE", "COMPLETED", "CANCELLED", "STOPPED"]
    },
    ChargeSession: {"status": ["ACTIVE", "COMPLETED", "TERMINATED", "INTERRUPTED"]},
    Incident: {"status": ["NEW", "ACKNOWLEDGED", "INVESTIGATING", "RESOLVED", "CLOSED"]},
    Plan: {"status": ["DRAFT", "PROPOSED", "APPROVED", "IN_PROGRESS", "COMPLETED", "CANCELLED"]},
    TransferItem: {"status": ["PENDING", "DISPATCHED", "BLOCKED", "ARRIVED"]},
}
TABLES: dict[type, Table] = {}
for entity in ENTITIES:
    hints = get_type_hints(entity)
    columns = []
    if entity is Audit:
        columns.append(Column("sequence", Integer, primary_key=True, autoincrement=True))
    for item in fields(entity):
        hint = hints[item.name]
        nullable = type(None) in get_args(hint)
        if nullable:
            hint = next(h for h in get_args(hint) if h is not type(None))
        kind = {str: String(512), int: Integer, float: Float, bool: Boolean}.get(hint, JSON)
        args = (
            [ForeignKey(FOREIGN_KEYS[(entity, item.name)])]
            if (entity, item.name) in FOREIGN_KEYS
            else []
        )
        columns.append(
            Column(
                item.name,
                kind,
                *args,
                primary_key=item.name == "id" and entity is not Audit,
                nullable=False if item.name == "id" else nullable,
                unique=(entity is User and item.name in {"email", "student_number"})
                or (entity is Plan and item.name == "origin_key")
                or (entity is Audit and item.name == "id"),
            )
        )
    constraints = []
    for name, values in STATUS_CHECKS.get(entity, {}).items():
        constraints.append(
            CheckConstraint(name + " IN (" + ",".join(repr(v) for v in values) + ")")
        )
    if entity in {Vehicle, PrivateVehicle}:
        constraints.append(CheckConstraint("battery_percent >= 0 AND battery_percent <= 100"))
    if entity is Vehicle:
        constraints.append(CheckConstraint("version >= 1"))
        constraints.append(UniqueConstraint("parking_space_id"))
    if entity is Space:
        constraints.append(UniqueConstraint("vehicle_kind", "vehicle_id"))
    TABLES[entity] = Table(TABLE_NAMES[entity], metadata, *columns, *constraints)
schema_versions = Table("schema_versions", metadata, Column("version", Integer, primary_key=True))


class WritePolicy:
    """Portable transaction boundary; SQL row-lock syntax never reaches services."""

    def begin(self, connection, write: bool) -> None:
        if connection.dialect.name == "sqlite":
            connection.exec_driver_sql("BEGIN IMMEDIATE" if write else "BEGIN")
        else:
            connection.begin()

    def lock(self, connection, entity_type: type, ids: tuple[str, ...]) -> None:
        if connection.dialect.name != "sqlite" and ids:
            table = TABLES[entity_type]
            connection.execute(
                select(table.c.id)
                .where(table.c.id.in_(sorted(ids)))
                .order_by(table.c.id)
                .with_for_update()
            ).all()


class SQLRepository:
    def __init__(self, connection, entity_type: type, read_cache=None):
        self.connection, self.entity_type, self.table = connection, entity_type, TABLES[entity_type]
        self.read_cache = read_cache

    def list(self, **filters: Any) -> list:
        statement = select(*(self.table.c[f.name] for f in fields(self.entity_type)))
        for key in filters:
            require(key in self.table.c, "Trường truy vấn không hợp lệ.", "VALIDATION_ERROR", 422)
        if self.read_cache is not None:
            # A read transaction is one consistent DB snapshot. Load a small MVP
            # table once, filter locally, and return copies so callers cannot mutate
            # the cached records. No cache survives the transaction boundary.
            if self.entity_type not in self.read_cache:
                statement = statement.order_by(
                    self.table.c.sequence if self.entity_type is Audit else self.table.c.id
                )
                self.read_cache[self.entity_type] = [
                    dict(row) for row in self.connection.execute(statement).mappings()
                ]
            return [
                self.entity_type(**copy.deepcopy(row))
                for row in self.read_cache[self.entity_type]
                if all(row[key] == value for key, value in filters.items())
            ]
        for key, value in filters.items():
            statement = statement.where(self.table.c[key] == value)
        statement = statement.order_by(
            self.table.c.sequence if self.entity_type is Audit else self.table.c.id
        )
        return [
            self.entity_type(**dict(row)) for row in self.connection.execute(statement).mappings()
        ]

    def get(self, entity_id: str):
        if self.read_cache is not None and self.entity_type not in self.read_cache:
            # Point lookups (especially auth/session) keep their primary-key query;
            # bulk list reads benefit from the table cache, not the reverse.
            key = (self.entity_type, entity_id)
            if key not in self.read_cache:
                statement = select(*(self.table.c[f.name] for f in fields(self.entity_type))).where(
                    self.table.c.id == entity_id
                )
                row = self.connection.execute(statement).mappings().first()
                self.read_cache[key] = dict(row) if row else None
            row = self.read_cache[key]
            return self.entity_type(**copy.deepcopy(row)) if row is not None else None
        rows = self.list(id=entity_id)
        return rows[0] if rows else None

    def add(self, entity) -> None:
        require(self.read_cache is None, "Transaction chỉ đọc không được ghi dữ liệu.", "READ_ONLY")
        self.connection.execute(self.table.insert().values(**asdict(entity)))

    def save(self, entity) -> None:
        require(self.read_cache is None, "Transaction chỉ đọc không được ghi dữ liệu.", "READ_ONLY")
        require(
            self.entity_type not in {Audit, Snapshot},
            "Bản ghi bất biến chỉ được thêm.",
            "INVALID_STATE",
        )
        values = asdict(entity)
        self.connection.execute(
            self.table.update().where(self.table.c.id == entity.id).values(**values)
        )

    def remove(self, entity_id: str) -> None:
        require(self.read_cache is None, "Transaction chỉ đọc không được ghi dữ liệu.", "READ_ONLY")
        require(
            self.entity_type not in {Audit, Snapshot},
            "Không được xóa bản ghi bất biến.",
            "INVALID_STATE",
        )
        self.connection.execute(self.table.delete().where(self.table.c.id == entity_id))


class SQLTransaction:
    def __init__(self, connection, policy, read_only=False):
        self.connection, self.policy = connection, policy
        self.read_cache = {} if read_only else None
        self._now = None

    @property
    def now(self):
        if self._now is None:
            clock = self.repo(Clock).get("campus")
            self._now = utcnow() + timedelta(minutes=clock.offset_minutes if clock else 0)
        return self._now

    @now.setter
    def now(self, value):
        self._now = value

    def repo(self, entity_type):
        return SQLRepository(self.connection, entity_type, self.read_cache)

    def lock(self, entity_type, *ids):
        self.policy.lock(self.connection, entity_type, ids)

    def clear_business_data(self):
        require(self.read_cache is None, "Transaction chỉ đọc không được reset.", "READ_ONLY")
        # Whitelist, in dependency order; accounts, sessions and append-only audit survive.
        for entity in (
            SimulationRun,
            Snapshot,
            TransferItem,
            Plan,
            ChargeSession,
            ChargeRequest,
            Rental,
            Booking,
            ParkingBooking,
            Incident,
            Vehicle,
            Space,
            Point,
            PrivateVehicle,
            Hub,
        ):
            self.connection.execute(TABLES[entity].delete())


class SQLAlchemyTransactionManager:
    def __init__(self, url: str, policy: WritePolicy | None = None):
        self.policy = policy or WritePolicy()
        if url.startswith("sqlite:///") and ":memory:" not in url:
            Path(url.removeprefix("sqlite:///")).parent.mkdir(parents=True, exist_ok=True)
        options = {"future": True}
        if url.startswith("sqlite"):
            options["connect_args"] = {"check_same_thread": False, "timeout": 15}
            if ":memory:" in url:
                options["poolclass"] = StaticPool
        self.engine = create_engine(url, **options)
        if self.engine.dialect.name == "sqlite":

            @event.listens_for(self.engine, "connect")
            def configure(connection, _record):
                cursor = connection.cursor()
                cursor.execute("PRAGMA foreign_keys=ON")
                cursor.execute("PRAGMA journal_mode=WAL")
                cursor.execute("PRAGMA busy_timeout=15000")
                cursor.close()

    def initialize(self) -> None:
        metadata.create_all(self.engine)
        with self.engine.begin() as connection:
            if connection.execute(select(schema_versions)).first() is None:
                connection.execute(schema_versions.insert().values(version=1))
            if self.engine.dialect.name == "sqlite":
                for action in ("UPDATE", "DELETE"):
                    connection.exec_driver_sql(
                        f"CREATE TRIGGER IF NOT EXISTS audit_no_{action.lower()} BEFORE {action} ON audit_logs BEGIN SELECT RAISE(ABORT, 'audit is append-only'); END"
                    )

    @contextmanager
    def _transaction(self, write: bool):
        with self.engine.connect() as connection:
            try:
                self.policy.begin(connection, write)
                yield SQLTransaction(connection, self.policy, read_only=not write)
                connection.commit()
            except IntegrityError:
                connection.rollback()
                raise DomainError(
                    "RESOURCE_CONFLICT", "Dữ liệu xung đột hoặc tài nguyên vừa thay đổi."
                )
            except OperationalError as exc:
                connection.rollback()
                if any(
                    word in str(exc).lower()
                    for word in ("locked", "busy", "serialization", "deadlock")
                ):
                    raise DomainError(
                        "RESOURCE_CONFLICT",
                        "Có giao dịch khác đang sử dụng tài nguyên. Vui lòng tải lại.",
                    )
                raise
            except BaseException:
                connection.rollback()
                raise

    def read(self):
        return self._transaction(False)

    def write(self):
        return self._transaction(True)
