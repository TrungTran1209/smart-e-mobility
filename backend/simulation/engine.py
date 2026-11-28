"""P4 pure, identity-preserving discrete-event simulation. No database/HTTP imports."""

import copy
import math
from datetime import timedelta
from backend.shared.rules import parse, iso, overlap, require, checksum
from backend.charging.priority import priority
from backend.mobility.rules import rank_alternatives
from backend.charging.rules import charging_metrics

SCENARIOS = {
    "DEMAND_SURGE": ("Tăng nhu cầu di chuyển", {"demand_increase_percent": 120}),
    "HUB_CAPACITY_STRESS": ("Giảm sức chứa chỗ đỗ", {"closed_parking_spaces": 1}),
    "CHARGING_DEMAND_SURGE": ("Tăng nhu cầu sạc", {"charging_demand_increase_percent": 100}),
    "CHARGER_FAILURE": ("Cổng sạc gặp sự cố", {"failed_charging_points": 1}),
    "VEHICLE_CLUSTERING": (
        "Xe tập trung lệch",
        {"source_hub_id": "HUB_CAMPUS_EAST", "clustering_vehicle_count": 2},
    ),
}


class Workspace:
    def __init__(self, snapshot, parameters):
        self.state = copy.deepcopy(snapshot["payload"])
        self.start = parse(snapshot["captured_at"])
        self.model = snapshot["model_parameters"]
        self.parameters = parameters
        self.minute = 0.0
        self.serial = 0
        self.trips = []
        self.outcomes = []
        self.applied = set()
        self.hub_counters = {
            h["id"]: {
                "served": 0,
                "unmet": 0,
                "rejected": 0,
                "demand_acc": 0.0,
                "charging_acc": 0.0,
            }
            for h in self.state["hubs"]
        }
        self.peak = 0.0
        self.hub_peaks = {h["id"]: 0.0 for h in self.state["hubs"]}
        self.initial_ids = {v["id"] for v in self.state["vehicles"]}
        for rental in self.state["rentals"]:
            if rental["status"] == "ACTIVE":
                due = max(
                    0,
                    (parse(rental["started_at"]) - self.start).total_seconds() / 60
                    + self.model["travel_minutes"],
                )
                vehicle = self.find("vehicles", rental["vehicle_id"])
                target = (
                    vehicle["hub_id"]
                    if vehicle["parking_space_id"]
                    else self.destination(rental["start_hub_id"])
                )
                self.trips.append(
                    {
                        "vehicle_id": rental["vehicle_id"],
                        "target": target,
                        "due": due,
                        "rental_id": rental["id"],
                    }
                )

    @property
    def now(self):
        return self.start + timedelta(minutes=self.minute)

    def rows(self, kind):
        return self.state[kind]

    def find(self, kind, entity_id):
        return next(r for r in self.rows(kind) if r["id"] == entity_id)

    def identifier(self, prefix):
        self.serial += 1
        return f"SIM-{prefix}-{self.serial:05}"

    def held_vehicle(self, vehicle_id):
        plans = {p["id"] for p in self.rows("plans") if p["status"] in {"APPROVED", "IN_PROGRESS"}}
        return any(
            i["vehicle_id"] == vehicle_id and i["plan_id"] in plans and i["status"] != "ARRIVED"
            for i in self.rows("transfer_items")
        )

    def eligible(self, hub_id, horizon_minutes=None):
        if not self.find("hubs", hub_id)["active"]:
            return []
        end = iso(
            self.now
            + timedelta(
                minutes=self.model["travel_minutes"] if horizon_minutes is None else horizon_minutes
            )
        )
        return sorted(
            [
                v
                for v in self.rows("vehicles")
                if v["hub_id"] == hub_id
                and v["status"] in {"Available", "Reserved"}
                and v["battery_percent"] > 25
                and not self.held_vehicle(v["id"])
                and not any(
                    b["vehicle_id"] == v["id"]
                    and b["status"] == "RESERVED"
                    and overlap(iso(self.now), end, b["start_time"], b["end_time"])
                    for b in self.rows("bookings")
                )
                and not any(
                    r["vehicle_id"] == v["id"] and r["status"] == "ACTIVE"
                    for r in self.rows("rentals")
                )
                and not any(
                    s["vehicle_type"] == "SHARED"
                    and s["vehicle_id"] == v["id"]
                    and s["status"] == "ACTIVE"
                    for s in self.rows("sessions")
                )
            ],
            key=lambda v: (-v["battery_percent"], v["id"]),
        )

    def spaces(self, hub_id):
        held_plans = {
            p["id"] for p in self.rows("plans") if p["status"] in {"APPROVED", "IN_PROGRESS"}
        }
        held = {
            i["target_parking_space_id"]
            for i in self.rows("transfer_items")
            if i["plan_id"] in held_plans and i["status"] != "ARRIVED"
        }
        return [
            s
            for s in self.rows("spaces")
            if s["hub_id"] == hub_id
            and s["status"] != "Unavailable"
            and not s["vehicle_id"]
            and s["id"] not in held
            and not any(
                b["parking_space_id"] == s["id"]
                and b["status"] in {"RESERVED", "CHECKED_IN"}
                and parse(b["end_time"]) > self.now
                for b in self.rows("parking_bookings")
            )
        ]

    def capacity(self, hub_id):
        rows = [s for s in self.rows("spaces") if s["hub_id"] == hub_id]
        usable = sum(s["status"] != "Unavailable" for s in rows)
        occupied = sum(bool(s["vehicle_id"]) for s in rows)
        reserved = sum(s["status"] == "Reserved" and not s["vehicle_id"] for s in rows)
        return {
            "usable": usable,
            "occupied": occupied,
            "reserved": reserved,
            "utilization": (occupied + reserved) / usable * 100 if usable else None,
        }

    def destination(self, source_id):
        hubs = [h for h in self.rows("hubs") if h["active"] and h["id"] != source_id]
        weighted = [h["id"] for h in hubs for _ in range(max(1, math.ceil(h["returns_per_hour"])))]
        return weighted[self.serial % len(weighted)] if weighted else source_id

    def depart(self, vehicle):
        if vehicle["parking_space_id"]:
            space = self.find("spaces", vehicle["parking_space_id"])
            space.update(vehicle_kind=None, vehicle_id=None, status="Available")
        vehicle.update(hub_id=None, parking_space_id=None, status="In Use")

    def park(self, vehicle, hub_id, space):
        space.update(vehicle_kind="SHARED", vehicle_id=vehicle["id"], status="Occupied")
        vehicle.update(hub_id=hub_id, parking_space_id=space["id"], status="Available")

    def battery(self, request):
        return self.find(
            "vehicles" if request["vehicle_type"] == "SHARED" else "private_vehicles",
            request["vehicle_id"],
        )["battery_percent"]

    def enqueue(self, vehicle, kind="SHARED", hub_id=None):
        if any(
            r["vehicle_type"] == kind
            and r["vehicle_id"] == vehicle["id"]
            and r["status"] in {"QUEUED", "ACTIVE"}
            for r in self.rows("requests")
        ):
            return
        self.rows("requests").append(
            {
                "id": self.identifier("CHG"),
                "hub_id": hub_id or vehicle["hub_id"],
                "vehicle_type": kind,
                "vehicle_id": vehicle["id"],
                "context": "FLEET" if kind == "SHARED" else "PRIVATE",
                "status": "QUEUED",
                "queued_at": iso(self.now),
                "operator_override": False,
                "is_interrupted": False,
                "charging_point_id": None,
                "start_time": None,
                "end_time": None,
                "pickup_deadline": None,
            }
        )

    def close_session(self, session, interrupted=False, fault=False):
        session["status"] = "INTERRUPTED" if interrupted else "COMPLETED"
        request = self.find("requests", session["request_id"])
        request.update(status="QUEUED" if interrupted else "COMPLETED", charging_point_id=None)
        if interrupted:
            request["queued_at"] = request.get("queued_at") or session["started_at"]
            request["is_interrupted"] = request["is_interrupted"] or fault
        point = self.find("points", session["charging_point_id"])
        point["status"] = "Faulty" if fault else "Available"
        if request["vehicle_type"] == "SHARED":
            vehicle = self.find("vehicles", request["vehicle_id"])
            vehicle["status"] = (
                "In Use"
                if request["context"] == "RENTAL"
                else (
                    "Reserved"
                    if any(
                        b["vehicle_id"] == vehicle["id"] and b["status"] == "RESERVED"
                        for b in self.rows("bookings")
                    )
                    else "Available"
                )
            )

    def allocate(self):
        for request in self.rows("requests"):
            if (
                request["status"] == "QUEUED"
                and request.get("end_time")
                and self.now >= parse(request["end_time"])
            ):
                request.update(status="COMPLETED", charging_point_id=None, message="SCHEDULE_ENDED")
        for hub in self.rows("hubs"):
            if not hub["active"]:
                continue
            windows = [
                r
                for r in self.rows("requests")
                if r["hub_id"] == hub["id"]
                and r["status"] == "SCHEDULED"
                and r.get("start_time")
                and parse(r["start_time"]) <= self.now < parse(r["end_time"])
            ]
            held = {r["charging_point_id"] for r in windows}
            points = [
                p
                for p in self.rows("points")
                if p["hub_id"] == hub["id"] and p["status"] == "Available" and p["id"] not in held
            ]
            queue = [
                r
                for r in self.rows("requests")
                if r["hub_id"] == hub["id"] and r["status"] == "QUEUED"
            ]

            def key(r):
                booked = r["vehicle_type"] == "SHARED" and any(
                    b["vehicle_id"] == r["vehicle_id"]
                    and b["status"] == "RESERVED"
                    and self.now <= parse(b["start_time"]) <= self.now + timedelta(minutes=60)
                    for b in self.rows("bookings")
                )
                return priority(
                    self.battery(r),
                    r["queued_at"],
                    self.now,
                    r["operator_override"] or r["is_interrupted"],
                    booked,
                    r["id"],
                )

            queue.sort(key=key)
            for request in queue:
                if not points:
                    break
                if request["vehicle_type"] == "SHARED":
                    vehicle = self.find("vehicles", request["vehicle_id"])
                    if (
                        vehicle["hub_id"] != hub["id"]
                        or vehicle["status"] == "Maintenance"
                        or self.held_vehicle(vehicle["id"])
                    ):
                        continue
                battery = self.battery(request)
                if battery >= 100:
                    request["status"] = "COMPLETED"
                    continue
                point = points.pop(0)
                end = self.now + timedelta(
                    minutes=(100 - battery) / self.model["charge_rate_percent_per_minute"]
                )
                if request.get("end_time"):
                    end = min(end, parse(request["end_time"]))
                self.rows("sessions").append(
                    {
                        "id": self.identifier("CHS"),
                        "request_id": request["id"],
                        "charging_point_id": point["id"],
                        "vehicle_type": request["vehicle_type"],
                        "vehicle_id": request["vehicle_id"],
                        "hub_id": hub["id"],
                        "status": "ACTIVE",
                        "started_at": iso(self.now),
                        "progressed_at": iso(self.now),
                        "current_battery_percent": battery,
                        "estimated_end_time": iso(end),
                    }
                )
                point["status"] = "In use"
                request.update(status="ACTIVE", charging_point_id=point["id"])
                if request["vehicle_type"] == "SHARED" and request["context"] == "FLEET":
                    self.find("vehicles", request["vehicle_id"])["status"] = "Charging"

    def transfer(self, entry, index):
        source = self.find("hubs", entry["source_hub_id"])
        target = self.find("hubs", entry["target_hub_id"])
        pending = {b["vehicle_id"] for b in self.rows("bookings") if b["status"] == "RESERVED"}
        choices = [v for v in self.eligible(source["id"]) if v["id"] not in pending]
        spaces, quantity = self.spaces(target["id"]), entry["quantity"]
        valid = (
            source["active"]
            and target["active"]
            and len(choices) - quantity
            >= math.ceil(source["new_requests_per_hour"]) + self.model["safety_reserve"]
            and len(spaces) >= quantity
        )
        outcome = {
            "index": index,
            "apply_at_minute": entry["apply_at_minute"],
            "requested_quantity": quantity,
            "applied_quantity": quantity if valid else 0,
            "status": "APPLIED" if valid else "REJECTED",
            "vehicle_ids": [],
            "reason": (
                None
                if valid
                else "Không đủ xe, dự trữ nguồn hoặc chỗ đích tại thời điểm can thiệp."
            ),
        }
        if valid:
            for vehicle, space in zip(choices[:quantity], spaces[:quantity]):
                for request in self.rows("requests"):
                    if (
                        request["vehicle_type"] == "SHARED"
                        and request["vehicle_id"] == vehicle["id"]
                        and request["status"] == "QUEUED"
                    ):
                        request["status"] = "CANCELLED"
                self.depart(vehicle)
                self.park(vehicle, target["id"], space)
                outcome["vehicle_ids"].append(vehicle["id"])
        self.outcomes.append(outcome)

    def scenario(self, input):
        target = self.find("hubs", input["target_hub_id"])
        kind, p = input["scenario_type"], input["parameters"]
        if kind == "HUB_CAPACITY_STRESS":
            for space in self.spaces(target["id"])[: p["closed_parking_spaces"]]:
                space["status"] = "Unavailable"
        elif kind == "CHARGER_FAILURE":
            points = [
                r
                for r in self.rows("points")
                if r["hub_id"] == target["id"] and r["status"] != "Faulty"
            ]
            for point in points[: p["failed_charging_points"]]:
                for session in self.rows("sessions"):
                    if (
                        session["status"] == "ACTIVE"
                        and session["charging_point_id"] == point["id"]
                    ):
                        self.close_session(session, True, True)
                point["status"] = "Faulty"
                for request in self.rows("requests"):
                    if (
                        request["status"] == "SCHEDULED"
                        and request.get("charging_point_id") == point["id"]
                    ):
                        candidates = [
                            p
                            for p in self.rows("points")
                            if p["hub_id"] == point["hub_id"]
                            and p["status"] != "Faulty"
                            and not any(
                                r["id"] != request["id"]
                                and r["status"] in {"SCHEDULED", "ACTIVE"}
                                and r.get("start_time")
                                and r.get("charging_point_id") == p["id"]
                                and overlap(
                                    request["start_time"],
                                    request["end_time"],
                                    r["start_time"],
                                    r["end_time"],
                                )
                                for r in self.rows("requests")
                            )
                        ]
                        request["charging_point_id"] = candidates[0]["id"] if candidates else None
                        request["message"] = (
                            "Đã chuyển lịch sang cổng thay thế."
                            if candidates
                            else "Cổng gặp lỗi; cần đổi giờ hoặc hủy lịch."
                        )
        elif kind == "VEHICLE_CLUSTERING":
            self.transfer(
                {
                    "source_hub_id": p["source_hub_id"],
                    "target_hub_id": target["id"],
                    "quantity": p["clustering_vehicle_count"],
                    "apply_at_minute": 0,
                },
                -1,
            )

    def step(self, minute, input=None):
        elapsed = minute - self.minute
        self.minute = minute
        for session in self.rows("sessions"):
            if session["status"] != "ACTIVE":
                continue
            dt = max(0, (self.now - parse(session["progressed_at"])).total_seconds() / 60)
            battery = min(
                100,
                session["current_battery_percent"]
                + dt * self.model["charge_rate_percent_per_minute"],
            )
            session.update(current_battery_percent=battery, progressed_at=iso(self.now))
            self.find(
                "vehicles" if session["vehicle_type"] == "SHARED" else "private_vehicles",
                session["vehicle_id"],
            )["battery_percent"] = battery
            request = self.find("requests", session["request_id"])
            if battery >= 100 - 1e-8 or (
                request.get("end_time") and self.now >= parse(request["end_time"])
            ):
                self.close_session(session)
            elif any(
                r["status"] == "SCHEDULED"
                and r.get("charging_point_id") == session["charging_point_id"]
                and parse(r["start_time"]) <= self.now < parse(r["end_time"])
                for r in self.rows("requests")
            ):
                self.close_session(session, True)
        for booking in self.rows("bookings"):
            if booking["status"] == "RESERVED" and self.now >= min(
                parse(booking["pickup_deadline"]), parse(booking["end_time"])
            ):
                booking["status"] = "EXPIRED"
                vehicle = self.find("vehicles", booking["vehicle_id"])
                if vehicle["status"] == "Reserved" and not any(
                    b["vehicle_id"] == vehicle["id"] and b["status"] == "RESERVED"
                    for b in self.rows("bookings")
                ):
                    vehicle["status"] = "Available"
        for booking in self.rows("parking_bookings"):
            if booking["status"] == "RESERVED" and self.now >= min(
                parse(booking["pickup_deadline"]), parse(booking["end_time"])
            ):
                booking["status"] = "EXPIRED"
                space = self.find("spaces", booking["parking_space_id"])
                if not space["vehicle_id"]:
                    remains = any(
                        b["parking_space_id"] == space["id"]
                        and b["status"] == "RESERVED"
                        and parse(b["end_time"]) > self.now
                        for b in self.rows("parking_bookings")
                    )
                    space["status"] = "Reserved" if remains else "Available"
                for request in self.rows("requests"):
                    if (
                        request.get("parking_reservation_id") == booking["id"]
                        and request["status"] == "SCHEDULED"
                    ):
                        request.update(status="CANCELLED", charging_point_id=None)
        self.process_returns()
        for hub in self.rows("hubs"):
            if not hub["active"]:
                continue
            counters = self.hub_counters[hub["id"]]
            multiplier = (
                1 + input["parameters"]["demand_increase_percent"] / 100
                if input
                and input["scenario_type"] == "DEMAND_SURGE"
                and hub["id"] == input["target_hub_id"]
                else 1
            )
            counters["demand_acc"] += hub["new_requests_per_hour"] / 60 * elapsed * multiplier
            due = math.floor(counters["demand_acc"] + 1e-9)
            counters["demand_acc"] -= due
            for _ in range(due):
                eligible = self.eligible(hub["id"])
                if not eligible:
                    counters["unmet"] += 1
                    continue
                vehicle = eligible[0]
                for request in self.rows("requests"):
                    if (
                        request["vehicle_type"] == "SHARED"
                        and request["vehicle_id"] == vehicle["id"]
                        and request["status"] == "QUEUED"
                    ):
                        request["status"] = "CANCELLED"
                self.depart(vehicle)
                vehicle["battery_percent"] = max(
                    0, vehicle["battery_percent"] - 0.6 * self.model["travel_minutes"]
                )
                self.serial += 1
                self.trips.append(
                    {
                        "vehicle_id": vehicle["id"],
                        "target": self.destination(hub["id"]),
                        "due": minute + self.model["travel_minutes"],
                    }
                )
                counters["served"] += 1
            if (
                input
                and input["scenario_type"] == "CHARGING_DEMAND_SURGE"
                and hub["id"] == input["target_hub_id"]
            ):
                counters["charging_acc"] += (
                    input["parameters"]["charging_demand_increase_percent"] / 100 * 2 / 60 * elapsed
                )
                arrivals = math.floor(counters["charging_acc"] + 1e-9)
                counters["charging_acc"] -= arrivals
                for _ in range(arrivals):
                    spaces = self.spaces(hub["id"])
                    if not spaces:
                        counters["rejected"] += 1
                        continue
                    private = {"id": self.identifier("PRIVATE"), "battery_percent": 40}
                    self.rows("private_vehicles").append(private)
                    spaces[0].update(
                        status="Occupied", vehicle_kind="PRIVATE", vehicle_id=private["id"]
                    )
                    self.enqueue(private, "PRIVATE", hub["id"])
        self.allocate()

    def process_returns(self):
        """Existing rentals return once; a rental charging at a Hub reuses its bay."""
        for trip in list(self.trips):
            if trip["due"] > self.minute:
                continue
            vehicle = self.find("vehicles", trip["vehicle_id"])
            own = (
                self.find("spaces", vehicle["parking_space_id"])
                if vehicle["parking_space_id"] and vehicle["hub_id"] == trip["target"]
                else None
            )
            spaces = [own] if own else self.spaces(trip["target"])
            if not spaces:
                self.hub_counters[trip["target"]]["rejected"] += 1
                trip["due"] = self.minute + 1
                continue
            self.park(vehicle, trip["target"], spaces[0])
            self.trips.remove(trip)
            if trip.get("rental_id"):
                rental = self.find("rentals", trip["rental_id"])
                rental.update(status="COMPLETED", end_hub_id=trip["target"], ended_at=iso(self.now))
                self.find("bookings", rental["reservation_id"])["status"] = "COMPLETED"
                for request in self.rows("requests"):
                    if (
                        request["vehicle_type"] == "SHARED"
                        and request["vehicle_id"] == vehicle["id"]
                        and request["context"] == "RENTAL"
                        and request["status"] in {"ACTIVE", "QUEUED"}
                    ):
                        request.update(context="FLEET", student_id=None, rental_session_id=None)
            if any(
                s["vehicle_type"] == "SHARED"
                and s["vehicle_id"] == vehicle["id"]
                and s["status"] == "ACTIVE"
                for s in self.rows("sessions")
            ):
                vehicle["status"] = "Charging"
            elif any(
                b["vehicle_id"] == vehicle["id"] and b["status"] == "RESERVED"
                for b in self.rows("bookings")
            ):
                vehicle["status"] = "Reserved"
            if vehicle["battery_percent"] <= 25:
                self.enqueue(vehicle)

    def redirect_state(self):
        result = []
        for hub in self.rows("hubs"):
            cap, eligible = self.capacity(hub["id"]), self.eligible(hub["id"], 1 / 60000)
            metrics = charging_metrics(
                self.rows("points"),
                self.rows("sessions"),
                self.rows("requests"),
                self.rows("vehicles"),
                self.rows("private_vehicles"),
                self.rows("bookings"),
                hub["id"],
                self.now,
                self.model["charge_rate_percent_per_minute"],
            )
            metrics.pop("request_waits")
            result.append(
                {
                    "hub": hub,
                    "resources": {
                        "available_vehicles": len(eligible),
                        "high_battery_vehicles": sum(v["battery_percent"] > 80 for v in eligible),
                        "spaces_available_for_return": (
                            len(self.spaces(hub["id"])) if hub["active"] else 0
                        ),
                        "effective_utilization_percent": cap["utilization"],
                        **metrics,
                    },
                }
            )
        return result

    def kpis(self, hub_id=None):
        hubs = [
            h for h in self.rows("hubs") if h["active"] and (hub_id is None or h["id"] == hub_id)
        ]
        capacities = [self.capacity(h["id"]) for h in hubs]
        counters = [self.hub_counters[h["id"]] for h in hubs]
        usable = sum(c["usable"] for c in capacities)
        utilization = (
            sum(c["occupied"] + c["reserved"] for c in capacities) / usable * 100
            if usable
            else None
        )
        for hub, cap in zip(hubs, capacities):
            if cap["utilization"] is not None:
                self.hub_peaks[hub["id"]] = max(self.hub_peaks[hub["id"]], cap["utilization"])
        if hub_id is None:
            self.peak = max(self.hub_peaks.values(), default=0)
        waits = [
            r["resources"]["estimated_wait_minutes"]
            for r in self.redirect_state()
            if any(h["id"] == r["hub"]["id"] for h in hubs)
        ]
        return {
            "available_vehicles": sum(len(self.eligible(h["id"], 1 / 60000)) for h in hubs),
            "served_demand": sum(c["served"] for c in counters),
            "unmet_demand": sum(c["unmet"] for c in counters),
            "rejected_returns": sum(c["rejected"] for c in counters),
            "charging_queue_length": sum(
                r["status"] == "QUEUED" and any(h["id"] == r["hub_id"] for h in hubs)
                for r in self.rows("requests")
            ),
            "faulty_charging_points": sum(
                p["status"] == "Faulty" and any(h["id"] == p["hub_id"] for h in hubs)
                for p in self.rows("points")
            ),
            "estimated_wait_minutes": (
                max(waits) if waits and all(w is not None for w in waits) else None
            ),
            "effective_utilization_percent": utilization,
            "peak_utilization_percent": (
                (self.peak if hub_id is None else self.hub_peaks[hub_id]) if usable else None
            ),
        }

    def verify(self):
        require(
            {v["id"] for v in self.rows("vehicles")} == self.initial_ids,
            "Mô hình làm thay đổi danh tính đội xe.",
        )
        occupied = [
            (s["vehicle_kind"], s["vehicle_id"]) for s in self.rows("spaces") if s["vehicle_id"]
        ]
        require(len(occupied) == len(set(occupied)), "Một xe nằm ở nhiều chỗ đỗ.")
        for vehicle in self.rows("vehicles"):
            if vehicle["parking_space_id"]:
                space = self.find("spaces", vehicle["parking_space_id"])
                require(
                    space["vehicle_kind"] == "SHARED"
                    and space["vehicle_id"] == vehicle["id"]
                    and space["hub_id"] == vehicle["hub_id"],
                    "Vị trí mô phỏng không nhất quán.",
                )
        for space in self.rows("spaces"):
            if space["vehicle_kind"] == "SHARED" and space["vehicle_id"]:
                require(
                    self.find("vehicles", space["vehicle_id"])["parking_space_id"] == space["id"],
                    "Chỗ đỗ còn giữ xe đã ở nơi khác.",
                )
        sessions = [s for s in self.rows("sessions") if s["status"] == "ACTIVE"]
        require(
            len({s["charging_point_id"] for s in sessions}) == len(sessions),
            "Trùng cổng sạc trong mô phỏng.",
        )
        require(
            len({(s["vehicle_type"], s["vehicle_id"]) for s in sessions}) == len(sessions),
            "Một xe có nhiều phiên sạc active.",
        )
        for session in sessions:
            require(
                self.find("points", session["charging_point_id"])["status"] == "In use",
                "Phiên active không có cổng In use.",
            )
            if session["vehicle_type"] == "SHARED":
                vehicle = self.find("vehicles", session["vehicle_id"])
                require(
                    vehicle["hub_id"] == session["hub_id"] and vehicle["parking_space_id"],
                    "Xe đang sạc không còn ở đúng Hub.",
                )


def run_engine(snapshot, input):
    before = checksum(snapshot)
    horizon, step = input["horizon_minutes"], input["step_minutes"]
    frames, states = [], []
    for scenario in (False, True):
        ws = Workspace(snapshot, input["parameters"])
        if scenario:
            ws.scenario(input)
        interventions = input["parameters"]["pre_transfers"] if scenario else []
        grid = [0.0]
        while grid[-1] + step < horizon - 1e-9:
            grid.append(grid[-1] + step)
        grid.append(horizon)
        timeline = []
        while True:
            ws.process_returns()
            for index, transfer in enumerate(interventions):
                if index not in ws.applied and transfer["apply_at_minute"] <= ws.minute + 1e-9:
                    ws.transfer(transfer, index)
                    ws.applied.add(index)
            ws.allocate()
            ws.verify()
            current = ws.kpis()
            if any(abs(ws.minute - point) < 1e-7 for point in grid):
                timeline.append({"minute": ws.minute, **current})
            if ws.minute >= horizon - 1e-9:
                break
            times = [horizon, ws.minute + 1] + [x for x in grid if x > ws.minute + 1e-8]
            times += [
                t["apply_at_minute"]
                for i, t in enumerate(interventions)
                if i not in ws.applied and t["apply_at_minute"] > ws.minute + 1e-8
            ]
            times += [t["due"] for t in ws.trips if t["due"] > ws.minute + 1e-8]
            for session in ws.rows("sessions"):
                if session["status"] == "ACTIVE":
                    minute = (parse(session["estimated_end_time"]) - ws.start).total_seconds() / 60
                    if minute > ws.minute + 1e-8:
                        times.append(minute)
            for row in ws.rows("requests") + ws.rows("bookings") + ws.rows("parking_bookings"):
                if row["status"] in {"SCHEDULED", "RESERVED", "ACTIVE", "QUEUED"}:
                    for field in ["start_time", "end_time", "pickup_deadline"]:
                        if row.get(field):
                            minute = (parse(row[field]) - ws.start).total_seconds() / 60
                            if minute > ws.minute + 1e-8:
                                times.append(minute)
            ws.step(min(times), input if scenario else None)
        frames.append(timeline)
        states.append(ws)
    baseline, scenario = states
    b, s = baseline.kpis(), scenario.kpis()
    delta = {k: s[k] - b[k] if s[k] is not None and b[k] is not None else None for k in b}
    impacts = []
    for hub in baseline.rows("hubs"):
        hb, hs = baseline.kpis(hub["id"]), scenario.kpis(hub["id"])
        impacts.append(
            {
                "hub_id": hub["id"],
                "baseline": hb,
                "scenario": hs,
                "delta": {
                    k: hs[k] - hb[k] if hs[k] is not None and hb[k] is not None else None
                    for k in hb
                },
            }
        )
    intent = {
        "DEMAND_SURGE": "pickup",
        "HUB_CAPACITY_STRESS": "return",
        "VEHICLE_CLUSTERING": "return",
        "CHARGING_DEMAND_SURGE": "charging",
        "CHARGER_FAILURE": "charging",
    }[input["scenario_type"]]
    redirect = rank_alternatives(
        scenario.redirect_state(), input["target_hub_id"], intent, iso(scenario.now)
    )
    recommendations = [
        {
            "type": "USER_REDIRECT",
            "hub_id": input["target_hub_id"],
            "alternative_hub_id": (
                redirect["alternatives"][0]["hub_id"] if redirect["alternatives"] else None
            ),
            "vehicle_count": None,
            "redirect": redirect,
            "explanation": "Gợi ý trên trạng thái giả định cuối kỳ. "
            + (
                redirect["alternatives"][0]["reason"]
                if redirect["alternatives"]
                else redirect["empty_reason"] or "Hub vẫn đủ tài nguyên, chưa cần chuyển."
            ),
        }
    ]
    if s["unmet_demand"] > 0:
        recommendations.append(
            {
                "type": "REDISTRIBUTION",
                "hub_id": input["target_hub_id"],
                "alternative_hub_id": None,
                "vehicle_count": s["unmet_demand"],
                "redirect": None,
                "explanation": "Thử phương án B điều chuyển sớm; mức cải thiện phải được tính lại trên cùng snapshot.",
            }
        )
    if s["charging_queue_length"]:
        recommendations.append(
            {
                "type": "ADJUST_CHARGING",
                "hub_id": input["target_hub_id"],
                "alternative_hub_id": None,
                "vehicle_count": None,
                "redirect": None,
                "explanation": "Kiểm tra hàng đợi và cổng lỗi trong vận hành trước khi can thiệp ưu tiên.",
            }
        )
    return {
        "captured_at": snapshot["captured_at"],
        "snapshot_checksum": snapshot["checksum"],
        "baseline": b,
        "scenario": s,
        "delta": delta,
        "hub_impacts": impacts,
        "timeline": [
            {
                "minute": a["minute"],
                "baseline": {k: a[k] for k in b},
                "scenario": {k: z[k] for k in b},
            }
            for a, z in zip(frames[0], frames[1])
        ],
        "recommendations": recommendations,
        "assumptions": [
            "Profile nhu cầu demo; không phải dự báo hành vi thực tế.",
            "Chuyến đi 18 phút, tiêu hao 0.6 điểm pin/phút; đích chọn tất định theo trọng số returns profile.",
            "Xe chung bảo toàn ID; mỗi lượt trả phải thuộc một chuyến đã tồn tại.",
            "Yêu cầu đã giữ nhưng không có arrival giả định sẽ no-show đúng hạn.",
            "Sạc 1 điểm pin/phút; xe cá nhân vẫn đỗ sau khi đầy.",
            "Nhu cầu sạc tăng tạo lượt xe cá nhân giả định pin 40%, chỉ nhận khi còn chỗ.",
            "Pre-transfer tức thời tại phút chỉ định, all-or-nothing; không tự điều chuyển live.",
        ],
        "isolation_verified": checksum(snapshot) == before,
        "pre_transfer_outcomes": [o for o in scenario.outcomes if o["index"] >= 0],
    }
