"""P1: resource invariants, availability, capacity and pure redirect adapter."""

from datetime import timedelta
from backend.reservation.models import Booking, ParkingBooking, Rental
from backend.charging.models import ChargeSession
from backend.mobility.models import Hub, Space, Vehicle
from backend.operations.models import Plan, TransferItem
from backend.shared.rules import data, require, iso, parse, overlap
from backend.mobility.rules import rank_alternatives
from backend.shared.common import get, staff, audit


class MobilityService:
    def __init__(self, context):
        self.ctx = context

    def hub(self, tx, hub_id, active=False):
        hub = get(tx, Hub, hub_id)
        if active:
            require(hub.active, "Hub hiện đang tạm ngừng tiếp nhận.", "HUB_INACTIVE")
        return hub

    def holds(self, tx):
        plans = {p.id for p in tx.repo(Plan).list() if p.status in {"APPROVED", "IN_PROGRESS"}}
        return [
            i for i in tx.repo(TransferItem).list() if i.plan_id in plans and i.status != "ARRIVED"
        ]

    def rentable(self, tx, vehicle, start=None, end=None, ignore_plan=None):
        now = iso(tx.now)
        start, end = start or now, end or iso(tx.now + timedelta(milliseconds=1))
        hub = tx.repo(Hub).get(vehicle.hub_id) if vehicle.hub_id else None
        if (
            not hub
            or not hub.active
            or vehicle.battery_percent <= 25
            or vehicle.status not in {"Available", "Reserved"}
        ):
            return False
        if any(i.vehicle_id == vehicle.id and i.plan_id != ignore_plan for i in self.holds(tx)):
            return False
        if any(
            b.status == "RESERVED" and overlap(start, end, b.start_time, b.end_time)
            for b in tx.repo(Booking).list(vehicle_id=vehicle.id)
        ):
            return False
        if tx.repo(Rental).list(vehicle_id=vehicle.id, status="ACTIVE"):
            return False
        return not tx.repo(ChargeSession).list(
            vehicle_type="SHARED", vehicle_id=vehicle.id, status="ACTIVE"
        )

    def vehicle(self, tx, vehicle):
        return {
            **data(vehicle),
            "low_battery": vehicle.battery_percent <= 25,
            "rentable": self.rentable(tx, vehicle),
        }

    def free_spaces(self, tx, hub_id, start=None, end=None, ignore_parking=None, ignore_plan=None):
        hub = self.hub(tx, hub_id)
        if not hub.active:
            return []
        held = {i.target_parking_space_id for i in self.holds(tx) if i.plan_id != ignore_plan}
        result = []
        for s in tx.repo(Space).list(hub_id=hub_id):
            if s.status == "Unavailable" or s.vehicle_id or s.id in held:
                continue
            bookings = [
                b
                for b in tx.repo(ParkingBooking).list(parking_space_id=s.id)
                if b.id != ignore_parking
                and b.status in {"RESERVED", "CHECKED_IN"}
                and parse(b.end_time) > tx.now
            ]
            if any(not start or overlap(start, end, b.start_time, b.end_time) for b in bookings):
                continue
            result.append(s)
        return result

    def capacity(self, tx, hub_id):
        hub = self.hub(tx, hub_id)
        spaces = tx.repo(Space).list(hub_id=hub_id)
        counts = {
            k: sum(s.status == k for s in spaces)
            for k in ["Occupied", "Reserved", "Available", "Unavailable"]
        }
        usable = len(spaces) - counts["Unavailable"]
        effective = (counts["Occupied"] + counts["Reserved"]) / usable * 100 if usable else None
        return {
            "total_spaces": len(spaces),
            "usable_capacity": usable,
            "occupied": counts["Occupied"],
            "reserved": counts["Reserved"],
            "available": counts["Available"],
            "unavailable": counts["Unavailable"],
            "spaces_available_for_return": len(self.free_spaces(tx, hub_id)) if hub.active else 0,
            "physical_occupancy_percent": counts["Occupied"] / usable * 100 if usable else None,
            "effective_utilization_percent": effective,
            "capacity_warning": effective is not None and effective >= 80,
        }

    def catalog(self, tx, actor, search=""):
        return [
            {**data(h), "capacity": self.capacity(tx, h.id)}
            for h in tx.repo(Hub).list()
            if (h.active or actor.role != "STUDENT")
            and search.casefold() in (h.name + h.address).casefold()
        ]

    def sync_space(self, tx, space):
        if space.status == "Unavailable":
            return
        held = any(i.target_parking_space_id == space.id for i in self.holds(tx))
        booked = any(
            b.status == "RESERVED" and parse(b.end_time) > tx.now
            for b in tx.repo(ParkingBooking).list(parking_space_id=space.id)
        )
        space.status = (
            "Occupied" if space.vehicle_id else "Reserved" if held or booked else "Available"
        )
        tx.repo(Space).save(space)

    def sync_vehicle(self, tx, vehicle):
        if vehicle.status == "Maintenance":
            return
        before = vehicle.status
        if tx.repo(Rental).list(vehicle_id=vehicle.id, status="ACTIVE"):
            vehicle.status = "In Use"
        elif tx.repo(ChargeSession).list(
            vehicle_type="SHARED", vehicle_id=vehicle.id, status="ACTIVE"
        ):
            vehicle.status = "Charging"
        elif any(b.status == "RESERVED" for b in tx.repo(Booking).list(vehicle_id=vehicle.id)):
            vehicle.status = "Reserved"
        else:
            vehicle.status = "Available"
        if vehicle.status != before:
            vehicle.version += 1
        tx.repo(Vehicle).save(vehicle)

    def depart(self, tx, vehicle):
        if vehicle.parking_space_id:
            space = get(tx, Space, vehicle.parking_space_id)
            require(
                space.vehicle_kind == "SHARED" and space.vehicle_id == vehicle.id,
                "Vị trí xe không khớp chỗ đỗ.",
                "RESOURCE_CONFLICT",
            )
            space.vehicle_id, space.vehicle_kind = None, None
            self.sync_space(tx, space)
        vehicle.hub_id = vehicle.parking_space_id = None
        vehicle.version += 1
        tx.repo(Vehicle).save(vehicle)

    def park_shared(self, tx, vehicle, hub_id, space_id=None, plan_id=None):
        self.hub(tx, hub_id, True)
        if vehicle.hub_id == hub_id and vehicle.parking_space_id:
            require(
                not space_id or space_id == vehicle.parking_space_id,
                "Xe đã đỗ tại một chỗ khác.",
                "RESOURCE_CONFLICT",
            )
            return get(tx, Space, vehicle.parking_space_id)
        require(vehicle.parking_space_id is None, "Xe đang ở chỗ đỗ khác.", "RESOURCE_CONFLICT")
        choices = self.free_spaces(tx, hub_id, ignore_plan=plan_id)
        if space_id:
            get(tx, Space, space_id)
            choices = [s for s in choices if s.id == space_id]
        require(bool(choices), "Hub không còn chỗ nhận xe phù hợp.", "HUB_FULL")
        space = choices[0]
        tx.lock(Space, space.id)
        space.vehicle_kind, space.vehicle_id, space.status = "SHARED", vehicle.id, "Occupied"
        tx.repo(Space).save(space)
        vehicle.hub_id, vehicle.parking_space_id = hub_id, space.id
        vehicle.version += 1
        tx.repo(Vehicle).save(vehicle)
        return space

    def maintenance(self, tx, actor, kind, entity_id, status, reason):
        staff(actor)
        require(reason.strip(), "Vui lòng nhập lý do bảo trì.", "VALIDATION_ERROR", 422)
        entity = get(tx, Vehicle if kind == "vehicle" else Space, entity_id)
        tx.lock(type(entity), entity_id)
        before = data(entity)
        if kind == "vehicle":
            require(
                (entity.status, status)
                in {("Available", "Maintenance"), ("Maintenance", "Available")},
                "Xe hiện không thể chuyển trạng thái bảo trì.",
            )
            require(
                not any(b.status == "RESERVED" for b in tx.repo(Booking).list(vehicle_id=entity_id))
                and not any(i.vehicle_id == entity_id for i in self.holds(tx)),
                "Xe đã được giữ cho một nghiệp vụ.",
                "RESOURCE_CONFLICT",
            )
            self.ctx.charging.cancel_queued(tx, entity.id, "VEHICLE_MAINTENANCE")
            entity.version += 1
        else:
            require(
                not entity.vehicle_id
                and (entity.status, status)
                in {("Available", "Unavailable"), ("Unavailable", "Available")},
                "Chỉ bảo trì chỗ trống chưa được giữ.",
            )
        entity.status = status
        tx.repo(type(entity)).save(entity)
        audit(tx, actor, "RESOURCE_MAINTENANCE", entity, before, {**data(entity), "reason": reason})
        if kind != "vehicle":
            self.capacity_event(tx, entity.hub_id)
        return data(entity)

    def capacity_event(self, tx, hub_id):
        cap = self.capacity(tx, hub_id)
        if cap["capacity_warning"]:
            self.ctx.operations.report_incident(
                tx,
                None,
                {
                    "type": "HUB_OVER_CAPACITY",
                    "severity": "MEDIUM",
                    "title": "Hub đạt ngưỡng cảnh báo sức chứa",
                    "description": "Mức sử dụng hiệu dụng đạt từ 80%.",
                    "hub_id": hub_id,
                    "resource_type": "Hub",
                    "resource_id": hub_id,
                },
            )

    def redirect_state(self, tx, vehicle_type=None):
        result = []
        for hub in tx.repo(Hub).list():
            cap = self.capacity(tx, hub.id)
            eligible = [
                v
                for v in tx.repo(Vehicle).list(hub_id=hub.id)
                if self.rentable(tx, v) and (not vehicle_type or v.type == vehicle_type)
            ]
            chg = self.ctx.charging.metrics(tx, hub.id)
            result.append(
                {
                    "hub": data(hub),
                    "resources": {
                        "available_vehicles": len(eligible),
                        "high_battery_vehicles": sum(v.battery_percent > 80 for v in eligible),
                        "spaces_available_for_return": cap["spaces_available_for_return"],
                        "effective_utilization_percent": cap["effective_utilization_percent"],
                        **chg,
                    },
                }
            )
        return result

    def alternatives(self, tx, hub_id, intent, vehicle_type=None):
        return rank_alternatives(self.redirect_state(tx, vehicle_type), hub_id, intent, iso(tx.now))
