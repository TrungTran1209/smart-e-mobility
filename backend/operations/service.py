"""P4: dashboard, incident lifecycle and atomic redistribution."""

import math
from datetime import timedelta
from backend.reservation.models import Booking, ParkingBooking, Rental, User
from backend.charging.models import ChargeRequest, Point
from backend.mobility.models import Hub, Space, Vehicle
from backend.operations.models import Incident, Plan, TransferItem
from backend.reservation.auth import public_user
from backend.shared.rules import data, iso, parse, require
from backend.shared.common import get, staff, new_id, audit

SEVERITIES = ["LOW", "MEDIUM", "HIGH", "CRITICAL"]


class OperationsService:
    def __init__(self, context):
        self.ctx = context

    def dashboard(self, tx, actor):
        staff(actor)
        hubs = []
        for hub in tx.repo(Hub).list():
            vehicles = tx.repo(Vehicle).list(hub_id=hub.id)
            points = tx.repo(Point).list(hub_id=hub.id)
            cap = self.ctx.mobility.capacity(tx, hub.id)
            hubs.append(
                {
                    "hub_id": hub.id,
                    "name": hub.name,
                    "active": hub.active,
                    "capacity": cap,
                    "vehicles": {
                        "total": len(vehicles),
                        "rentable": sum(self.ctx.mobility.rentable(tx, v) for v in vehicles),
                        **{
                            s: sum(v.status == s for v in vehicles)
                            for s in ["Available", "Reserved", "In Use", "Charging", "Maintenance"]
                        },
                    },
                    "charging": {
                        **self.ctx.charging.metrics(tx, hub.id),
                        "total_points": len(points),
                        "faulty_points": sum(p.status == "Faulty" for p in points),
                        "in_use_points": sum(p.status == "In use" for p in points),
                    },
                    "demand": {
                        "forecast_demand": math.ceil(hub.new_requests_per_hour),
                        "expected_returns": math.ceil(hub.returns_per_hour),
                    },
                    "open_incident_count": sum(
                        i.status != "CLOSED" for i in tx.repo(Incident).list(hub_id=hub.id)
                    ),
                }
            )
        all_vehicles = tx.repo(Vehicle).list()
        return {
            "as_of": iso(tx.now),
            "sources": [
                {"module": p, "status": "FRESH", "as_of": iso(tx.now), "error": None}
                for p in ["P1", "P2", "P3"]
            ],
            "hubs": hubs,
            "totals": {
                "active_hubs": sum(h["active"] for h in hubs),
                "shared_vehicles": len(all_vehicles),
                "rentable_vehicles": sum(self.ctx.mobility.rentable(tx, v) for v in all_vehicles),
                "in_use_vehicles": sum(v.status == "In Use" for v in all_vehicles),
                "queued_charging_requests": len(tx.repo(ChargeRequest).list(status="QUEUED")),
                "open_incidents": sum(i.status != "CLOSED" for i in tx.repo(Incident).list()),
            },
        }

    def hub_detail(self, tx, actor, hub_id):
        summary = next(
            (h for h in self.dashboard(tx, actor)["hubs"] if h["hub_id"] == hub_id), None
        )
        require(summary is not None, "Không tìm thấy Hub.", "NOT_FOUND", 404)
        return {
            "summary": summary,
            "vehicles": [
                self.ctx.mobility.vehicle(tx, v) for v in tx.repo(Vehicle).list(hub_id=hub_id)
            ],
            "parking_spaces": [data(s) for s in tx.repo(Space).list(hub_id=hub_id)],
            "charging_points": [data(p) for p in tx.repo(Point).list(hub_id=hub_id)],
            "incidents": [data(i) for i in tx.repo(Incident).list(hub_id=hub_id)],
        }

    def report_incident(self, tx, actor, payload):
        kind = payload["type"]
        severity = payload["severity"]
        require(
            kind
            in {
                "VEHICLE_FAILURE",
                "CHARGER_FAILURE",
                "HUB_OVER_CAPACITY",
                "VEHICLE_SHORTAGE",
                "OTHER",
            }
            and severity in SEVERITIES,
            "Loại hoặc mức độ sự cố không hợp lệ.",
            "VALIDATION_ERROR",
            422,
        )
        require(
            payload["title"].strip() and payload["description"].strip(),
            "Cần tiêu đề và mô tả sự cố.",
            "VALIDATION_ERROR",
            422,
        )
        hub_id, resource_type, resource_id = (
            payload.get(k) for k in ["hub_id", "resource_type", "resource_id"]
        )
        if hub_id:
            get(tx, Hub, hub_id)
        if resource_id:
            classes = {"Vehicle": Vehicle, "Point": Point, "Space": Space, "Hub": Hub}
            require(
                resource_type in classes, "Loại tài nguyên không hợp lệ.", "VALIDATION_ERROR", 422
            )
            resource = get(tx, classes[resource_type], resource_id)
            require(
                not hub_id
                or (resource.id if resource_type == "Hub" else resource.hub_id) == hub_id,
                "Tài nguyên không thuộc Hub đã chọn.",
                "VALIDATION_ERROR",
                422,
            )
        existing = next(
            (
                i
                for i in tx.repo(Incident).list()
                if resource_id
                and i.status != "CLOSED"
                and (i.hub_id, i.resource_type, i.resource_id, i.type)
                == (hub_id, resource_type, resource_id, kind)
            ),
            None,
        )
        at = iso(tx.now)
        if existing:
            before = data(existing)
            existing.occurrence_count += 1
            existing.last_seen_at = at
            if SEVERITIES.index(severity) > SEVERITIES.index(existing.severity):
                existing.severity = severity
            existing.timeline.append(
                {
                    "at": at,
                    "actor_id": actor.id if actor else "SYSTEM",
                    "action": "deduplicated",
                    "note": payload["description"],
                }
            )
            tx.repo(Incident).save(existing)
            audit(tx, actor, "INCIDENT_DEDUPLICATED", existing, before)
            return existing, False
        incident = Incident(
            new_id("INC"),
            kind,
            severity,
            payload["title"].strip(),
            payload["description"].strip(),
            at,
            at,
            iso(tx.now + timedelta(minutes=30)),
            hub_id,
            resource_type,
            resource_id,
            timeline=[
                {
                    "at": at,
                    "actor_id": actor.id if actor else "SYSTEM",
                    "action": "created",
                    "note": payload["description"],
                }
            ],
        )
        tx.repo(Incident).add(incident)
        audit(tx, actor, "INCIDENT_CREATED", incident)
        return incident, True

    def incident_action(
        self, tx, actor, incident_id, action, owner_id=None, resolution_summary=None, note=None
    ):
        staff(actor)
        incident = get(tx, Incident, incident_id)
        require(incident.status != "CLOSED", "Sự cố đã đóng và không thể sửa.")
        before = data(incident)
        transitions = {
            "acknowledge": ("NEW", "ACKNOWLEDGED"),
            "start_investigation": ("ACKNOWLEDGED", "INVESTIGATING"),
            "resolve": ("INVESTIGATING", "RESOLVED"),
            "close": ("RESOLVED", "CLOSED"),
        }
        if action in transitions:
            source, target = transitions[action]
            require(incident.status == source, "Chuyển trạng thái sự cố không hợp lệ.")
            if action == "resolve":
                require(
                    bool(resolution_summary and resolution_summary.strip()),
                    "Vui lòng ghi tóm tắt xử lý.",
                    "VALIDATION_ERROR",
                    422,
                )
                incident.resolution_summary = resolution_summary.strip()
            incident.status = target
        elif action == "assign":
            person = get(tx, User, owner_id)
            staff(person)
            incident.owner_id = person.id
        elif action == "add_note":
            require(bool(note and note.strip()), "Vui lòng nhập ghi chú.", "VALIDATION_ERROR", 422)
        else:
            require(False, "Hành động sự cố không hợp lệ.", "VALIDATION_ERROR", 422)
        incident.timeline.append(
            {
                "at": iso(tx.now),
                "actor_id": actor.id,
                "action": action,
                "note": note or resolution_summary or owner_id or "",
            }
        )
        tx.repo(Incident).save(incident)
        audit(tx, actor, "INCIDENT_" + action.upper(), incident, before)
        return data(incident)

    def escalate(self, tx, events):
        for incident in tx.repo(Incident).list():
            if incident.status in {"RESOLVED", "CLOSED"} or incident.severity == "CRITICAL":
                continue
            changed, before = False, data(incident)
            while tx.now >= parse(incident.escalation_at) and incident.severity != "CRITICAL":
                incident.severity = SEVERITIES[SEVERITIES.index(incident.severity) + 1]
                at = incident.escalation_at
                incident.escalation_at = iso(parse(at) + timedelta(minutes=30))
                incident.timeline.append(
                    {
                        "at": at,
                        "actor_id": "SYSTEM",
                        "action": "escalated",
                        "note": "Sự cố chưa xử lý thêm 30 phút.",
                    }
                )
                events.append(
                    {
                        "at": at,
                        "module": "P4",
                        "type": "INCIDENT_ESCALATED",
                        "entity_id": incident.id,
                        "message": "Tăng mức độ sự cố kéo dài.",
                        "details": {"severity": incident.severity},
                    }
                )
                changed = True
            if changed:
                tx.repo(Incident).save(incident)
                audit(tx, None, "INCIDENT_ESCALATED", incident, before)

    def eligible(self, tx, hub_id, ignore_plan=None):
        pending = {b.vehicle_id for b in tx.repo(Booking).list(status="RESERVED")}
        return sorted(
            [
                v
                for v in tx.repo(Vehicle).list(hub_id=hub_id)
                if v.id not in pending
                and self.ctx.mobility.rentable(
                    tx, v, iso(tx.now), iso(tx.now + timedelta(minutes=18)), ignore_plan
                )
            ],
            key=lambda v: (-v.battery_percent, v.id),
        )

    def analyze(self, tx, actor, horizon_minutes=60):
        staff(actor)
        require(
            horizon_minutes > 0 and math.isfinite(horizon_minutes),
            "Khoảng dự báo phải dương.",
            "VALIDATION_ERROR",
            422,
        )
        gaps, pools = [], {}
        for hub in tx.repo(Hub).list(active=True):
            pool = self.eligible(tx, hub.id)
            demand = math.ceil(hub.new_requests_per_hour * horizon_minutes / 60)
            pools[hub.id] = pool
            gaps.append(
                {
                    "hub_id": hub.id,
                    "eligible_count": len(pool),
                    "forecast_demand": demand,
                    "safety_reserve": 1,
                    "surplus": max(0, len(pool) - demand - 1),
                    "shortage": max(0, demand + 1 - len(pool)),
                    "return_slots": len(self.ctx.mobility.free_spaces(tx, hub.id)),
                }
            )
        surplus = {g["hub_id"]: g["surplus"] for g in gaps}
        recommendations = []
        for target in sorted(gaps, key=lambda g: (-g["shortage"], g["hub_id"])):
            shortage, slots = target["shortage"], target["return_slots"]
            for source in sorted(gaps, key=lambda g: (-g["surplus"], g["hub_id"])):
                sid = source["hub_id"]
                if sid == target["hub_id"]:
                    continue
                quantity = min(shortage, slots, surplus[sid])
                if quantity <= 0:
                    continue
                chosen, pools[sid] = pools[sid][:quantity], pools[sid][quantity:]
                surplus[sid] -= quantity
                shortage -= quantity
                slots -= quantity
                recommendations.append(
                    {
                        "source_hub_id": sid,
                        "target_hub_id": target["hub_id"],
                        "vehicle_ids": [v.id for v in chosen],
                        "quantity": quantity,
                        "rationale": f"Chuyển {quantity} xe; nguồn giữ đủ nhu cầu dự kiến và 1 xe dự trữ, đích còn chỗ nhận.",
                    }
                )
        return {
            "as_of": iso(tx.now),
            "horizon_minutes": horizon_minutes,
            "hub_gaps": gaps,
            "recommendations": recommendations,
            "assumptions": [
                "Nhu cầu từ profile demo, không phải dự báo ML.",
                "Dự trữ an toàn 1 xe/Hub.",
            ],
        }

    def validate_plan(self, tx, source_id, target_id, vehicle_ids, quantity=None, ignore_plan=None):
        require(
            source_id != target_id, "Hub nguồn và đích phải khác nhau.", "VALIDATION_ERROR", 422
        )
        require(
            vehicle_ids and len(vehicle_ids) == len(set(vehicle_ids)),
            "Danh sách xe phải không rỗng và không lặp.",
            "VALIDATION_ERROR",
            422,
        )
        require(
            quantity is None or len(vehicle_ids) == quantity,
            "Cần chọn đúng số xe yêu cầu của phương án.",
            "CONSTRAINT_VIOLATION",
        )
        source, target = self.ctx.mobility.hub(tx, source_id, True), self.ctx.mobility.hub(
            tx, target_id, True
        )
        tx.lock(Vehicle, *sorted(vehicle_ids))
        eligible = self.eligible(tx, source_id, ignore_plan)
        require(
            set(vehicle_ids).issubset({v.id for v in eligible}),
            "Có xe không còn đủ điều kiện điều chuyển.",
            "RESOURCE_CONFLICT",
        )
        require(
            len(eligible) - len(vehicle_ids) >= math.ceil(source.new_requests_per_hour) + 1,
            "Hub nguồn cần giữ đủ nhu cầu 60 phút và xe dự trữ.",
            "CONSTRAINT_VIOLATION",
        )
        spaces = self.ctx.mobility.free_spaces(tx, target.id, ignore_plan=ignore_plan)
        require(len(spaces) >= len(vehicle_ids), "Hub đích không đủ chỗ tiếp nhận.", "HUB_FULL")
        return spaces[: len(vehicle_ids)]

    def plan_payload(self, tx, plan):
        return {
            **data(plan),
            "items": [data(i) for i in tx.repo(TransferItem).list(plan_id=plan.id)],
        }

    def create_plan(self, tx, actor, source_hub_id, target_hub_id, vehicle_ids):
        staff(actor)
        self.validate_plan(tx, source_hub_id, target_hub_id, vehicle_ids)
        plan = Plan(
            new_id("PLAN"),
            source_hub_id,
            target_hub_id,
            vehicle_ids,
            len(vehicle_ids),
            actor.id,
            iso(tx.now),
        )
        tx.repo(Plan).add(plan)
        audit(tx, actor, "PLAN_CREATED", plan)
        return self.plan_payload(tx, plan)

    def edit_plan(self, tx, actor, plan_id, source_hub_id, target_hub_id, vehicle_ids):
        staff(actor)
        plan = get(tx, Plan, plan_id)
        require(plan.status in {"DRAFT", "PROPOSED"}, "Chỉ sửa phương án chưa duyệt.")
        self.validate_plan(tx, source_hub_id, target_hub_id, vehicle_ids)
        before = data(plan)
        plan.source_hub_id, plan.target_hub_id, plan.vehicle_ids, plan.requested_quantity = (
            source_hub_id,
            target_hub_id,
            vehicle_ids,
            len(vehicle_ids),
        )
        tx.repo(Plan).save(plan)
        audit(tx, actor, "PLAN_EDITED", plan, before)
        return self.plan_payload(tx, plan)

    def plan_action(self, tx, actor, plan_id, action):
        staff(actor)
        plan = get(tx, Plan, plan_id)
        before = data(plan)
        if action == "approve":
            staff(actor, supervisor=True)
            require(plan.status in {"DRAFT", "PROPOSED"}, "Phương án không còn chờ duyệt.")
            slots = self.validate_plan(
                tx,
                plan.source_hub_id,
                plan.target_hub_id,
                plan.vehicle_ids,
                plan.requested_quantity,
            )
            tx.lock(Space, *[s.id for s in slots])
            for vid, space in zip(plan.vehicle_ids, slots):
                self.ctx.charging.cancel_queued(tx, vid, "VEHICLE_TRANSFERRED")
                tx.repo(TransferItem).add(TransferItem(new_id("ITEM"), plan.id, vid, space.id))
                space.status = "Reserved"
                tx.repo(Space).save(space)
            plan.status, plan.approved_by, plan.approved_at = "APPROVED", actor.id, iso(tx.now)
        elif action == "dispatch":
            require(plan.status == "APPROVED", "Phương án cần được duyệt trước.")
            self.validate_plan(
                tx,
                plan.source_hub_id,
                plan.target_hub_id,
                plan.vehicle_ids,
                plan.requested_quantity,
                plan.id,
            )
            for item in tx.repo(TransferItem).list(plan_id=plan.id):
                self.ctx.mobility.depart(tx, get(tx, Vehicle, item.vehicle_id))
                item.status, item.departed_at = "DISPATCHED", iso(tx.now)
                tx.repo(TransferItem).save(item)
            plan.status = "IN_PROGRESS"
        elif action in {"cancel", "reject"}:
            if action == "reject":
                staff(actor, supervisor=True)
            require(
                plan.status in {"DRAFT", "PROPOSED", "APPROVED"},
                "Chỉ hủy/từ chối được trước khi xuất phát.",
            )
            slots = [
                get(tx, Space, i.target_parking_space_id)
                for i in tx.repo(TransferItem).list(plan_id=plan.id)
            ]
            plan.status = "CANCELLED"
            tx.repo(Plan).save(plan)
            for space in slots:
                self.ctx.mobility.sync_space(tx, space)
        else:
            require(False, "Hành động kế hoạch không hợp lệ.", "VALIDATION_ERROR", 422)
        tx.repo(Plan).save(plan)
        audit(tx, actor, "PLAN_" + action.upper(), plan, before)
        return self.plan_payload(tx, plan)

    def transfer_action(self, tx, actor, plan_id, item_id, status, note=None):
        staff(actor)
        plan, item = get(tx, Plan, plan_id), get(tx, TransferItem, item_id)
        require(
            plan.status == "IN_PROGRESS" and item.plan_id == plan.id,
            "Nhiệm vụ chưa xuất phát hoặc không thuộc kế hoạch.",
        )
        require(
            (item.status, status)
            in {
                ("DISPATCHED", "BLOCKED"),
                ("BLOCKED", "DISPATCHED"),
                ("DISPATCHED", "ARRIVED"),
                ("BLOCKED", "ARRIVED"),
            },
            "Chuyển trạng thái nhiệm vụ không hợp lệ.",
        )
        before = data(item)
        if status == "ARRIVED":
            vehicle = get(tx, Vehicle, item.vehicle_id)
            self.ctx.mobility.park_shared(
                tx, vehicle, plan.target_hub_id, item.target_parking_space_id, plan.id
            )
            item.arrived_at = iso(tx.now)
        item.status, item.note = status, note
        tx.repo(TransferItem).save(item)
        items = tx.repo(TransferItem).list(plan_id=plan.id)
        if len(items) == plan.requested_quantity > 0 and all(i.status == "ARRIVED" for i in items):
            plan.status = "COMPLETED"
            tx.repo(Plan).save(plan)
        audit(tx, actor, "TRANSFER_" + status, item, before)
        if status == "ARRIVED":
            self.ctx.mobility.capacity_event(tx, plan.target_hub_id)
        return self.plan_payload(tx, plan)

    def user_directory(self, tx, actor, search="", role=None):
        staff(actor)
        q = search.strip().casefold()
        bookings = tx.repo(Booking).list()
        rentals = tx.repo(Rental).list()
        parkings = tx.repo(ParkingBooking).list()
        charges = tx.repo(ChargeRequest).list()

        rows = []
        for u in tx.repo(User).list():
            if role and u.role != role:
                continue
            if q and q not in f"{u.id} {u.name} {u.email} {u.student_number}".casefold():
                continue
            user_bookings = [b for b in bookings if b.student_id == u.id]
            user_rentals = [r for r in rentals if r.student_id == u.id]
            user_parkings = [p for p in parkings if p.student_id == u.id]
            user_charges = [c for c in charges if c.student_id == u.id]

            active_booking = next((b for b in user_bookings if b.status == "RESERVED"), None)
            active_rental = next((r for r in user_rentals if r.status == "ACTIVE"), None)
            active_parking = next(
                (p for p in user_parkings if p.status in {"RESERVED", "CHECKED_IN"}), None
            )
            active_charge = next(
                (c for c in user_charges if c.status in {"SCHEDULED", "QUEUED", "ACTIVE"}), None
            )
            rows.append(
                {
                    **public_user(u),
                    "active": u.active,
                    "active_booking": data(active_booking),
                    "active_rental": data(active_rental),
                    "active_parking": data(active_parking),
                    "active_charging": data(active_charge),
                    "total_rentals": len(user_rentals),
                }
            )
        return rows
