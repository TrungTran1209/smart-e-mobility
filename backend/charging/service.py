"""P3: priority queue, paired schedules, session progress and charger failover."""

from datetime import timedelta
import math
from backend.reservation.models import Booking, ParkingBooking, PrivateVehicle, Rental
from backend.charging.models import ChargeRequest, ChargeSession, Point
from backend.mobility.models import Hub, Vehicle
from backend.shared.rules import data, iso, parse, interval, overlap, require
from backend.charging.priority import priority
from backend.shared.common import get, staff, student, owner, new_id, audit
from backend.charging.rules import charging_metrics


class ChargingService:
    RATE = 1.0

    def __init__(self, context):
        self.ctx = context

    def battery(self, tx, kind, vehicle_id):
        return get(tx, Vehicle if kind == "SHARED" else PrivateVehicle, vehicle_id).battery_percent

    def update_battery(self, tx, kind, vehicle_id, battery):
        vehicle = get(tx, Vehicle if kind == "SHARED" else PrivateVehicle, vehicle_id)
        battery = max(0.0, min(100.0, battery))
        if abs(vehicle.battery_percent - battery) > 1e-9:
            vehicle.battery_percent = battery
            if kind == "SHARED":
                vehicle.version += 1
            tx.repo(type(vehicle)).save(vehicle)

    def current(self, tx, kind, vehicle_id):
        return next(
            (
                r
                for r in tx.repo(ChargeRequest).list(vehicle_type=kind, vehicle_id=vehicle_id)
                if r.status in {"QUEUED", "ACTIVE"}
            ),
            None,
        )

    def priority_info(self, tx, request):
        waited = max(0, (tx.now - parse(request.queued_at or iso(tx.now))).total_seconds() / 60)
        booking = request.vehicle_type == "SHARED" and any(
            b.status == "RESERVED"
            and tx.now <= parse(b.start_time) <= tx.now + timedelta(minutes=60)
            for b in tx.repo(Booking).list(vehicle_id=request.vehicle_id)
        )
        critical = request.operator_override or request.is_interrupted
        bucket = (
            -1
            if waited >= 45
            else math.floor(self.battery(tx, request.vehicle_type, request.vehicle_id) / 10)
        )
        reason = (
            "Khôi phục sự cố / ưu tiên khẩn cấp"
            if critical
            else (
                "Có lịch nhận xe trong 60 phút"
                if booking
                else (
                    "Đã chờ từ 45 phút"
                    if waited >= 45
                    else f"Bậc pin {bucket * 10}–{min(100, bucket * 10 + 9)}%; cùng bậc theo FIFO"
                )
            )
        )
        return {
            "is_critical": critical,
            "has_upcoming_booking": booking,
            "waited_minutes": waited,
            "effective_bucket": bucket,
            "reason": reason,
        }

    def ordered_queue(self, tx, hub_id):
        rows = tx.repo(ChargeRequest).list(hub_id=hub_id, status="QUEUED")

        def key(r):
            info = self.priority_info(tx, r)
            return priority(
                self.battery(tx, r.vehicle_type, r.vehicle_id),
                r.queued_at,
                tx.now,
                info["is_critical"],
                info["has_upcoming_booking"],
                r.id,
            )

        return sorted(rows, key=key)

    def pool(self, tx, hub_id, ignore_request=None):
        held = {
            r.charging_point_id
            for r in tx.repo(ChargeRequest).list(hub_id=hub_id, status="SCHEDULED")
            if r.id != ignore_request
            and r.start_time
            and parse(r.start_time) <= tx.now < parse(r.end_time)
        }
        return [
            p for p in tx.repo(Point).list(hub_id=hub_id, status="Available") if p.id not in held
        ]

    def schedule_points(self, tx, hub_id, start, end, ignore_request=None, exclude_point=None):
        reserved = [
            r
            for r in tx.repo(ChargeRequest).list(hub_id=hub_id)
            if r.id != ignore_request
            and r.status in {"SCHEDULED", "ACTIVE"}
            and r.start_time
            and r.end_time
        ]
        return [
            p
            for p in tx.repo(Point).list(hub_id=hub_id)
            if p.status != "Faulty"
            and p.id != exclude_point
            and not any(
                r.charging_point_id == p.id and overlap(start, end, r.start_time, r.end_time)
                for r in reserved
            )
        ]

    def metrics(self, tx, hub_id):
        result = charging_metrics(
            *(
                [data(r) for r in tx.repo(kind).list()]
                for kind in (Point, ChargeSession, ChargeRequest, Vehicle, PrivateVehicle, Booking)
            ),
            hub_id,
            tx.now,
            self.RATE,
        )
        result.pop("request_waits")
        return result

    def serialize(self, tx, request):
        queue = self.ordered_queue(tx, request.hub_id)
        position = next((n for n, r in enumerate(queue, 1) if r.id == request.id), None)
        return {
            **data(request),
            "current_battery_percent": self.battery(tx, request.vehicle_type, request.vehicle_id),
            "priority": self.priority_info(tx, request) if request.status == "QUEUED" else None,
            "queue_position": position,
            "estimated_wait_minutes": (
                charging_metrics(
                    *(
                        [data(r) for r in tx.repo(kind).list()]
                        for kind in (
                            Point,
                            ChargeSession,
                            ChargeRequest,
                            Vehicle,
                            PrivateVehicle,
                            Booking,
                        )
                    ),
                    request.hub_id,
                    tx.now,
                    self.RATE,
                )["request_waits"].get(request.id)
                if position
                else None
            ),
        }

    def result(self, tx, request):
        sessions = tx.repo(ChargeSession).list(request_id=request.id)
        sessions.sort(key=lambda s: (s.status == "ACTIVE", s.started_at, s.id), reverse=True)
        parking = (
            tx.repo(ParkingBooking).get(request.parking_reservation_id)
            if request.parking_reservation_id
            else None
        )
        return {
            "request": self.serialize(tx, request),
            "session": data(sessions[0]) if sessions else None,
            "parking_reservation": data(parking) if parking else None,
        }

    def cancel_queued(self, tx, vehicle_id, reason):
        for request in tx.repo(ChargeRequest).list(
            vehicle_type="SHARED", vehicle_id=vehicle_id, context="FLEET", status="QUEUED"
        ):
            request.status, request.message = "CANCELLED", reason
            tx.repo(ChargeRequest).save(request)
            audit(tx, None, "CHARGING_QUEUE_CANCELLED", request)

    def _start(self, tx, request, point, events=None):
        tx.lock(Point, point.id)
        require(point.status == "Available", "Cổng sạc không còn trống.", "RESOURCE_CONFLICT")
        require(
            not tx.repo(ChargeSession).list(
                vehicle_type=request.vehicle_type, vehicle_id=request.vehicle_id, status="ACTIVE"
            ),
            "Xe đã có phiên sạc.",
            "CHARGING_ACTIVE",
        )
        battery = self.battery(tx, request.vehicle_type, request.vehicle_id)
        require(battery < 100, "Xe đã đầy pin.", "INVALID_STATE")
        end = tx.now + timedelta(minutes=(100 - battery) / self.RATE)
        if request.end_time:
            end = min(end, parse(request.end_time))
        session = ChargeSession(
            new_id("CHS"),
            request.id,
            point.id,
            request.vehicle_type,
            request.vehicle_id,
            request.hub_id,
            iso(tx.now),
            iso(tx.now),
            battery,
            battery,
            iso(end),
        )
        tx.repo(ChargeSession).add(session)
        request.status, request.charging_point_id, request.message = "ACTIVE", point.id, None
        point.status = "In use"
        tx.repo(ChargeRequest).save(request)
        tx.repo(Point).save(point)
        if request.vehicle_type == "SHARED":
            self.ctx.mobility.sync_vehicle(tx, get(tx, Vehicle, request.vehicle_id))
        audit(tx, None, "CHARGING_STARTED", session)
        if events is not None:
            events.append(
                self.event(tx, "SESSION_STARTED", session.id, "Đã cấp cổng sạc cho lượt chờ.")
            )
        return session

    def create_instant(
        self,
        tx,
        actor,
        vehicle_type,
        vehicle_id,
        hub_id,
        rental_session_id=None,
        parking_reservation_id=None,
        parking_space_id=None,
        battery_percent=None,
        automatic=False,
    ):
        self.ctx.mobility.hub(tx, hub_id, True)
        require(
            not self.current(tx, vehicle_type, vehicle_id),
            "Xe đã có yêu cầu đang chờ hoặc sạc.",
            "CHARGING_ALREADY_REQUESTED",
        )
        context = "PRIVATE"
        if vehicle_type == "SHARED":
            tx.lock(Vehicle, vehicle_id)
            vehicle = get(tx, Vehicle, vehicle_id)
            require(
                vehicle.status != "Maintenance"
                and not any(i.vehicle_id == vehicle.id for i in self.ctx.mobility.holds(tx)),
                "Xe đang bảo trì hoặc điều chuyển.",
                "RESOURCE_CONFLICT",
            )
            if actor and actor.role == "STUDENT":
                require(
                    rental_session_id is not None,
                    "Cần chọn chuyến đi đang hoạt động.",
                    "VALIDATION_ERROR",
                    422,
                )
                rental = self.ctx.reservation.active_rental(tx, actor, rental_session_id)
                require(
                    rental.vehicle_id == vehicle_id,
                    "Xe không thuộc chuyến đi này.",
                    "FORBIDDEN",
                    403,
                )
                self.ctx.mobility.park_shared(tx, vehicle, hub_id, parking_space_id)
                if battery_percent is not None:
                    self.update_battery(tx, "SHARED", vehicle_id, battery_percent)
                context = "RENTAL"
            else:
                if not automatic:
                    staff(actor)
                require(
                    not tx.repo(Rental).list(vehicle_id=vehicle_id, status="ACTIVE"),
                    "Xe đang được sinh viên sử dụng.",
                    "RESOURCE_CONFLICT",
                )
                context = "FLEET"
            require(
                vehicle.hub_id == hub_id and vehicle.parking_space_id,
                "Xe chưa có mặt tại Hub này.",
                "RESOURCE_CONFLICT",
            )
        else:
            student(actor)
            private = get(tx, PrivateVehicle, vehicle_id)
            owner(actor, private.student_id)
            parking = get(tx, ParkingBooking, parking_reservation_id)
            require(
                parking.student_id == actor.id
                and parking.private_vehicle_id == vehicle_id
                and parking.hub_id == hub_id
                and parking.status == "CHECKED_IN",
                "Cần chỗ đỗ đã check-in đúng xe và Hub.",
                "RESOURCE_CONFLICT",
            )
            if battery_percent is not None:
                self.update_battery(tx, "PRIVATE", vehicle_id, battery_percent)
        require(self.battery(tx, vehicle_type, vehicle_id) < 100, "Xe đã đầy pin.", "INVALID_STATE")
        require(
            automatic or any(p.status != "Faulty" for p in tx.repo(Point).list(hub_id=hub_id)),
            "Hub hiện không có cổng sạc hoạt động. Hãy chọn Hub khác.",
            "NO_WORKING_CHARGER",
        )
        request = ChargeRequest(
            new_id("CHG"),
            hub_id,
            vehicle_type,
            vehicle_id,
            context,
            "QUEUED",
            actor.id if context != "FLEET" else None,
            rental_session_id if context == "RENTAL" else None,
            parking_reservation_id if context == "PRIVATE" else None,
            queued_at=iso(tx.now),
        )
        tx.repo(ChargeRequest).add(request)
        audit(tx, actor, "CHARGING_REQUESTED", request)
        self.allocate(tx, hub_id)
        self.ctx.mobility.capacity_event(tx, hub_id)
        return get(tx, ChargeRequest, request.id)

    def ensure_low_battery(self, tx, vehicle):
        return self.current(tx, "SHARED", vehicle.id) or self.create_instant(
            tx, None, "SHARED", vehicle.id, vehicle.hub_id, automatic=True
        )

    def allocate(self, tx, hub_id, events=None):
        hub = get(tx, Hub, hub_id)
        for request in tx.repo(ChargeRequest).list(hub_id=hub_id, status="QUEUED"):
            if request.end_time and tx.now >= parse(request.end_time):
                request.status, request.charging_point_id, request.message = (
                    "COMPLETED",
                    None,
                    "SCHEDULE_ENDED",
                )
                tx.repo(ChargeRequest).save(request)
                audit(tx, None, "CHARGING_WINDOW_ENDED", request)
                if events is not None:
                    events.append(
                        self.event(
                            tx,
                            "CHARGING_WINDOW_ENDED",
                            request.id,
                            "Khung giờ sạc đã kết thúc khi đang chờ khôi phục.",
                        )
                    )
        if not hub.active:
            return
        for request in self.ordered_queue(tx, hub_id):
            points = self.pool(tx, hub_id)
            if not points:
                break
            if request.vehicle_type == "SHARED":
                vehicle = get(tx, Vehicle, request.vehicle_id)
                valid = (
                    vehicle.hub_id == hub_id
                    and vehicle.parking_space_id
                    and vehicle.status != "Maintenance"
                    and not any(i.vehicle_id == vehicle.id for i in self.ctx.mobility.holds(tx))
                )
                valid = valid and (
                    (
                        request.context == "RENTAL"
                        and bool(
                            tx.repo(Rental).list(id=request.rental_session_id, status="ACTIVE")
                        )
                    )
                    or (
                        request.context == "FLEET"
                        and not tx.repo(Rental).list(vehicle_id=vehicle.id, status="ACTIVE")
                    )
                )
            else:
                parking = tx.repo(ParkingBooking).get(request.parking_reservation_id)
                valid = parking and parking.status == "CHECKED_IN"
            if not valid:
                request.status, request.message = "CANCELLED", "RESOURCE_CHANGED"
                tx.repo(ChargeRequest).save(request)
                audit(tx, None, "CHARGING_REQUEST_CANCELLED", request)
                continue
            if self.battery(tx, request.vehicle_type, request.vehicle_id) >= 100:
                request.status = "COMPLETED"
                tx.repo(ChargeRequest).save(request)
                continue
            self._start(tx, request, points[0], events)

    def scheduled(
        self,
        tx,
        actor,
        private_vehicle_id,
        hub_id,
        end_time,
        expected_battery_percent,
        start_time=None,
        parking_space_id=None,
        charging_point_id=None,
    ):
        student(actor)
        require(
            expected_battery_percent < 100, "Pin dự kiến phải dưới 100%.", "VALIDATION_ERROR", 422
        )
        start, end = interval(start_time, end_time, tx.now)
        require(
            not any(
                r.status in {"SCHEDULED", "ACTIVE"}
                and r.start_time
                and overlap(start, end, r.start_time, r.end_time)
                for r in tx.repo(ChargeRequest).list(
                    vehicle_type="PRIVATE", vehicle_id=private_vehicle_id
                )
            ),
            "Xe đã có lịch sạc trùng giờ.",
            "SCHEDULE_CONFLICT",
        )
        parking = self.ctx.reservation.reserve_parking(
            tx, actor, private_vehicle_id, hub_id, end, start, parking_space_id
        )
        points = self.schedule_points(tx, hub_id, start, end)
        if charging_point_id:
            get(tx, Point, charging_point_id)
            points = [p for p in points if p.id == charging_point_id]
        require(
            bool(points),
            "Không còn cổng sạc phù hợp. Toàn bộ yêu cầu đỗ+sạc được hoàn tác.",
            "SCHEDULE_CONFLICT",
        )
        tx.lock(Point, points[0].id)
        request = ChargeRequest(
            new_id("CHG"),
            hub_id,
            "PRIVATE",
            private_vehicle_id,
            "PRIVATE",
            "SCHEDULED",
            actor.id,
            parking_reservation_id=parking.id,
            charging_point_id=points[0].id,
            start_time=start,
            end_time=end,
            pickup_deadline=parking.pickup_deadline,
            expected_battery_percent=expected_battery_percent,
        )
        tx.repo(ChargeRequest).add(request)
        audit(tx, actor, "CHARGING_SCHEDULED", request)
        return self.result(tx, request)

    def check_in(self, tx, actor, request_id, battery_percent=None):
        student(actor)
        request = get(tx, ChargeRequest, request_id)
        owner(actor, request.student_id)
        require(request.status == "SCHEDULED", "Lịch sạc không còn chờ check-in.")
        require(
            not self.current(tx, request.vehicle_type, request.vehicle_id),
            "Hãy dừng/hủy yêu cầu sạc hiện tại trước.",
            "CHARGING_ALREADY_REQUESTED",
        )
        require(
            self.battery(tx, "PRIVATE", request.vehicle_id) < 100 or battery_percent is not None,
            "Xe đã đầy pin.",
        )
        self.ctx.reservation.check_in(tx, actor, request.parking_reservation_id, internal=True)
        if battery_percent is not None:
            self.update_battery(tx, "PRIVATE", request.vehicle_id, battery_percent)
        require(
            self.battery(tx, "PRIVATE", request.vehicle_id) < 100,
            "Pin thực tế phải dưới 100%.",
            "VALIDATION_ERROR",
            422,
        )
        points = self.pool(tx, request.hub_id, ignore_request=request.id)
        points.sort(key=lambda p: (p.id != request.charging_point_id, p.id))
        require(
            bool(points),
            "Cổng chưa khả dụng; lượt check-in được hoàn tác. Hãy đổi giờ hoặc hủy lịch.",
            "RESOURCE_CONFLICT",
        )
        self._start(tx, request, points[0])
        return self.result(tx, request)

    def _close(self, tx, session, status, request_status, reason, events=None):
        session.status, session.ended_at, session.stop_reason = status, iso(tx.now), reason
        tx.repo(ChargeSession).save(session)
        request = get(tx, ChargeRequest, session.request_id)
        request.status, request.charging_point_id, request.message = request_status, None, reason
        if request_status == "QUEUED":
            request.queued_at = request.queued_at or session.started_at
        tx.repo(ChargeRequest).save(request)
        point = get(tx, Point, session.charging_point_id)
        if point.status != "Faulty":
            point.status = "Available"
            tx.repo(Point).save(point)
        if request.vehicle_type == "SHARED":
            self.ctx.mobility.sync_vehicle(tx, get(tx, Vehicle, request.vehicle_id))
        audit(tx, None, "CHARGING_" + status, session)
        if events is not None:
            events.append(self.event(tx, "SESSION_" + status, session.id, reason))

    def authorize(self, actor, request):
        if actor.role == "STUDENT":
            require(
                request.student_id == actor.id,
                "Yêu cầu sạc thuộc người dùng khác.",
                "FORBIDDEN",
                403,
            )
        else:
            staff(actor)

    def cancel(self, tx, actor, request_id, expired=False):
        request = get(tx, ChargeRequest, request_id)
        if not expired:
            self.authorize(actor, request)
        require(request.status in {"QUEUED", "SCHEDULED"}, "Chỉ hủy được yêu cầu chưa sạc.")
        before = data(request)
        if request.status == "SCHEDULED":
            self.ctx.reservation.cancel_parking(
                tx, actor, request.parking_reservation_id, expired=expired, internal=True
            )
        request.status, request.charging_point_id, request.message = (
            "CANCELLED",
            None,
            "NO_SHOW" if expired else "USER_CANCELLED",
        )
        tx.repo(ChargeRequest).save(request)
        audit(tx, actor, "CHARGING_CANCELLED", request, before)
        return self.result(tx, request)

    def stop(self, tx, actor, request_id):
        request = get(tx, ChargeRequest, request_id)
        self.authorize(actor, request)
        require(request.status == "ACTIVE", "Yêu cầu không có phiên đang sạc.")
        session = tx.repo(ChargeSession).list(request_id=request.id, status="ACTIVE")[0]
        self._close(tx, session, "TERMINATED", "STOPPED", "USER_STOPPED")
        self.allocate(tx, request.hub_id)
        return self.result(tx, get(tx, ChargeRequest, request.id))

    def finish_departure(self, tx, kind, vehicle_id, reason):
        request = self.current(tx, kind, vehicle_id)
        if not request:
            return
        if request.status == "QUEUED":
            request.status, request.message = "CANCELLED", reason
            tx.repo(ChargeRequest).save(request)
            audit(tx, None, "CHARGING_CANCELLED", request)
        else:
            session = tx.repo(ChargeSession).list(request_id=request.id, status="ACTIVE")[0]
            self._close(tx, session, "TERMINATED", "STOPPED", reason)

    def override(self, tx, actor, request_id, operator_override):
        staff(actor)
        request = get(tx, ChargeRequest, request_id)
        require(request.status == "QUEUED", "Chỉ đổi ưu tiên yêu cầu đang chờ.")
        before = data(request)
        request.operator_override = operator_override
        tx.repo(ChargeRequest).save(request)
        audit(tx, actor, "CHARGING_PRIORITY_CHANGED", request, before)
        self.allocate(tx, request.hub_id)
        return self.result(tx, get(tx, ChargeRequest, request.id))

    def point_status(self, tx, actor, point_id, status):
        staff(actor)
        point = get(tx, Point, point_id)
        require(
            (point.status, status)
            in {("Available", "Faulty"), ("In use", "Faulty"), ("Faulty", "Available")},
            "Chuyển trạng thái cổng không hợp lệ.",
        )
        before = data(point)
        affected = []
        if status == "Faulty":
            for session in tx.repo(ChargeSession).list(charging_point_id=point_id, status="ACTIVE"):
                self._close(tx, session, "INTERRUPTED", "QUEUED", "CHARGER_FAILURE")
                request = get(tx, ChargeRequest, session.request_id)
                request.is_interrupted = True
                tx.repo(ChargeRequest).save(request)
                affected.append(request.id)
            point.status = status
            tx.repo(Point).save(point)
            for request in tx.repo(ChargeRequest).list(
                charging_point_id=point_id, status="SCHEDULED"
            ):
                choices = self.schedule_points(
                    tx, point.hub_id, request.start_time, request.end_time, request.id, point_id
                )
                request.charging_point_id = choices[0].id if choices else None
                request.message = (
                    "Đã chuyển sang cổng thay thế."
                    if choices
                    else "Cổng gặp lỗi; vui lòng đổi giờ hoặc hủy lịch."
                )
                tx.repo(ChargeRequest).save(request)
                affected.append(request.id)
            self.ctx.operations.report_incident(
                tx,
                actor,
                {
                    "type": "CHARGER_FAILURE",
                    "severity": "HIGH",
                    "title": "Cổng sạc cần kiểm tra",
                    "description": f"Cổng {point.id} gặp lỗi; đã xử lý các phiên/lịch liên quan.",
                    "hub_id": point.hub_id,
                    "resource_type": "Point",
                    "resource_id": point.id,
                },
            )
        else:
            point.status = status
            tx.repo(Point).save(point)
            for request in tx.repo(ChargeRequest).list(hub_id=point.hub_id, status="SCHEDULED"):
                if request.charging_point_id is None:
                    choices = self.schedule_points(
                        tx, point.hub_id, request.start_time, request.end_time, request.id
                    )
                    if choices:
                        request.charging_point_id, request.message = (
                            choices[0].id,
                            "Đã khôi phục cổng cho lịch sạc.",
                        )
                        tx.repo(ChargeRequest).save(request)
        self.allocate(tx, point.hub_id)
        audit(tx, actor, "CHARGER_STATUS_CHANGED", point, before)
        return {"point": data(point), "affected_request_ids": affected}

    @staticmethod
    def event(tx, kind, entity_id, message, **details):
        return {
            "at": iso(tx.now),
            "module": "P3",
            "type": kind,
            "entity_id": entity_id,
            "message": message,
            "details": details,
        }

    def tick(self, tx, events):
        for session in tx.repo(ChargeSession).list(status="ACTIVE"):
            elapsed = max(0, (tx.now - parse(session.progressed_at)).total_seconds() / 60)
            if elapsed:
                session.current_battery_percent = min(
                    100, session.current_battery_percent + elapsed * self.RATE
                )
                session.progressed_at = iso(tx.now)
                self.update_battery(
                    tx, session.vehicle_type, session.vehicle_id, session.current_battery_percent
                )
                tx.repo(ChargeSession).save(session)
                events.append(
                    self.event(
                        tx,
                        "SESSION_PROGRESSED",
                        session.id,
                        "Pin tăng trong khoảng thực sự sạc.",
                        battery_percent=session.current_battery_percent,
                    )
                )
            request = get(tx, ChargeRequest, session.request_id)
            if session.current_battery_percent >= 100 - 1e-8 or (
                request.end_time and tx.now >= parse(request.end_time)
            ):
                self._close(
                    tx,
                    session,
                    "COMPLETED",
                    "COMPLETED",
                    (
                        "BATTERY_FULL"
                        if session.current_battery_percent >= 100 - 1e-8
                        else "SCHEDULE_ENDED"
                    ),
                    events,
                )
            elif any(
                r.id != request.id
                and r.status == "SCHEDULED"
                and r.charging_point_id == session.charging_point_id
                and parse(r.start_time) <= tx.now < parse(r.end_time)
                for r in tx.repo(ChargeRequest).list(hub_id=session.hub_id)
            ):
                self._close(tx, session, "INTERRUPTED", "QUEUED", "SCHEDULED_SLOT_RESERVED", events)
        self.ctx.reservation.expire(tx, events)
        for request in tx.repo(ChargeRequest).list(status="SCHEDULED"):
            if tx.now >= min(parse(request.pickup_deadline), parse(request.end_time)):
                self.cancel(tx, None, request.id, expired=True)
                events.append(
                    self.event(
                        tx, "SCHEDULE_EXPIRED", request.id, "Hủy lịch sạc và nhả chỗ chưa nhận."
                    )
                )
                events.append(
                    {
                        "at": iso(tx.now),
                        "module": "P2",
                        "type": "PARKING_RESERVATION_EXPIRED",
                        "entity_id": request.parking_reservation_id,
                        "message": "Thu hồi chỗ đỗ cùng lịch sạc quá hạn check-in.",
                        "details": {"charging_request_id": request.id},
                    }
                )
        for request in tx.repo(ChargeRequest).list(status="QUEUED"):
            # Edge crossing is detected by the coordinator's previous time.
            elapsed = (tx.now - parse(request.queued_at)).total_seconds() / 60
            previous = getattr(tx, "previous_time", tx.now)
            if elapsed >= 45 and (previous - parse(request.queued_at)).total_seconds() / 60 < 45:
                events.append(
                    self.event(
                        tx, "STARVATION_PROMOTED", request.id, "Yêu cầu đã qua ngưỡng chờ 45 phút."
                    )
                )
        for hub in tx.repo(Hub).list():
            self.allocate(tx, hub.id, events)
