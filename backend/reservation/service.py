"""P2: booking, rental and private parking. No database imports or child commits."""

from datetime import timedelta
from backend.reservation.models import Booking, ParkingBooking, PrivateVehicle, Rental, User
from backend.charging.models import ChargeRequest, ChargeSession
from backend.mobility.models import Space, Vehicle
from backend.shared.rules import data, require, iso, parse, interval, overlap
from backend.shared.common import get, student, owner, new_id, audit


class ReservationService:
    def __init__(self, context):
        self.ctx = context

    def options(self, tx, hub_id, end_time, start_time=None, vehicle_type=None):
        self.ctx.mobility.hub(tx, hub_id, True)
        start, end = interval(start_time, end_time, tx.now)
        rows = []
        for vehicle in tx.repo(Vehicle).list(hub_id=hub_id):
            if vehicle_type and vehicle.type != vehicle_type:
                continue
            available = self.ctx.mobility.rentable(tx, vehicle, start, end)
            rows.append(
                {
                    "vehicle": self.ctx.mobility.vehicle(tx, vehicle),
                    "available": available,
                    "reasons": (
                        []
                        if available
                        else ["Xe không đủ pin, trạng thái hoặc có lịch/quyền giữ xung đột."]
                    ),
                }
            )
        redirect = self.ctx.mobility.alternatives(tx, hub_id, "pickup", vehicle_type)
        return {
            "options": rows,
            "alternative_hub_ids": [h["hub_id"] for h in redirect["alternatives"]],
        }

    def create(
        self, tx, actor, vehicle_id, end_time, start_time=None, expected_vehicle_version=None
    ):
        student(actor)
        tx.lock(User, actor.id)
        tx.lock(Vehicle, vehicle_id)
        start, end = interval(start_time, end_time, tx.now)
        require(
            not any(
                b.status in {"RESERVED", "PICKED_UP"}
                for b in tx.repo(Booking).list(student_id=actor.id)
            ),
            "Bạn đang có đơn chờ nhận hoặc chuyến chưa kết thúc.",
            "RESOURCE_CONFLICT",
        )
        vehicle = get(tx, Vehicle, vehicle_id)
        require(
            expected_vehicle_version is None or vehicle.version == expected_vehicle_version,
            "Xe đã thay đổi từ lần xem trước.",
            "RESOURCE_CONFLICT",
        )
        require(
            self.ctx.mobility.rentable(tx, vehicle, start, end),
            "Xe không còn khả dụng trong khoảng giờ này.",
            "RESOURCE_CONFLICT",
        )
        before = data(vehicle)
        self.ctx.charging.cancel_queued(tx, vehicle.id, "VEHICLE_RESERVED")
        booking = Booking(
            new_id("RES"),
            actor.id,
            vehicle.id,
            vehicle.hub_id,
            start,
            end,
            iso(parse(start) + timedelta(minutes=15)),
        )
        tx.repo(Booking).add(booking)
        vehicle.status = "Reserved"
        vehicle.version += 1
        tx.repo(Vehicle).save(vehicle)
        audit(
            tx,
            actor,
            "VEHICLE_RESERVED",
            booking,
            after={
                "reservation": data(booking),
                "vehicle_before": before,
                "vehicle_after": data(vehicle),
            },
        )
        return {"reservation": data(booking), "vehicle": self.ctx.mobility.vehicle(tx, vehicle)}

    def cancel(self, tx, actor, booking_id, expired=False):
        booking = get(tx, Booking, booking_id)
        if not expired:
            student(actor)
            owner(actor, booking.student_id)
        tx.lock(User, booking.student_id)
        tx.lock(Vehicle, booking.vehicle_id)
        require(booking.status == "RESERVED", "Chỉ hủy được đơn chưa nhận xe.")
        before = data(booking)
        booking.status = "EXPIRED" if expired else "CANCELLED"
        tx.repo(Booking).save(booking)
        self.ctx.mobility.sync_vehicle(tx, get(tx, Vehicle, booking.vehicle_id))
        audit(tx, actor, "RESERVATION_" + booking.status, booking, before)
        return data(booking)

    def pickup(self, tx, actor, booking_id):
        student(actor)
        booking = get(tx, Booking, booking_id)
        owner(actor, booking.student_id)
        tx.lock(User, actor.id)
        tx.lock(Vehicle, booking.vehicle_id)
        require(booking.status == "RESERVED", "Đơn không còn ở trạng thái chờ nhận.")
        require(tx.now >= parse(booking.start_time), "Chưa đến giờ nhận xe.", "BOOKING_NOT_STARTED")
        require(
            tx.now < min(parse(booking.pickup_deadline), parse(booking.end_time)),
            "Đã quá hạn nhận xe.",
            "BOOKING_EXPIRED",
        )
        self.ctx.mobility.hub(tx, booking.hub_id, True)
        vehicle = get(tx, Vehicle, booking.vehicle_id)
        require(
            vehicle.hub_id == booking.hub_id
            and vehicle.battery_percent > 25
            and vehicle.status != "Maintenance",
            "Xe không còn đủ điều kiện nhận.",
            "VEHICLE_NOT_RENTABLE",
        )
        require(
            not any(i.vehicle_id == vehicle.id for i in self.ctx.mobility.holds(tx)),
            "Xe đang được giữ để điều chuyển.",
            "RESOURCE_CONFLICT",
        )
        self.ctx.charging.finish_departure(tx, "SHARED", vehicle.id, "PICKUP")
        rental = Rental(
            new_id("TRIP"), booking.id, actor.id, vehicle.id, booking.hub_id, iso(tx.now)
        )
        tx.repo(Rental).add(rental)
        booking.status, booking.rental_session_id = "PICKED_UP", rental.id
        tx.repo(Booking).save(booking)
        self.ctx.mobility.depart(tx, vehicle)
        self.ctx.mobility.sync_vehicle(tx, vehicle)
        audit(tx, actor, "VEHICLE_PICKED_UP", rental)
        return {
            "reservation": data(booking),
            "rental": data(rental),
            "vehicle": self.ctx.mobility.vehicle(tx, vehicle),
            "parking_space": None,
            "charging_request": None,
        }

    def active_rental(self, tx, actor, rental_id):
        rental = get(tx, Rental, rental_id)
        owner(actor, rental.student_id)
        require(rental.status == "ACTIVE", "Chuyến đi đã kết thúc.")
        return rental

    def return_vehicle(
        self, tx, actor, rental_id, hub_id, parking_space_id=None, battery_percent=None
    ):
        student(actor)
        rental = self.active_rental(tx, actor, rental_id)
        tx.lock(User, actor.id)
        tx.lock(Vehicle, rental.vehicle_id)
        vehicle = get(tx, Vehicle, rental.vehicle_id)
        active = tx.repo(ChargeSession).list(
            vehicle_type="SHARED", vehicle_id=vehicle.id, status="ACTIVE"
        )
        if active and battery_percent is not None:
            require(
                abs(battery_percent - vehicle.battery_percent) < 1e-7,
                "Pin đang được phiên sạc cập nhật. Hãy dùng mức pin hiện tại.",
                "VALIDATION_ERROR",
                422,
            )
        before = data(rental)
        space = self.ctx.mobility.park_shared(tx, vehicle, hub_id, parking_space_id)
        if battery_percent is not None and not active:
            vehicle.battery_percent = battery_percent
            vehicle.version += 1
            tx.repo(Vehicle).save(vehicle)
        rental.status, rental.end_hub_id, rental.ended_at = "COMPLETED", hub_id, iso(tx.now)
        rental.duration_minutes = round((tx.now - parse(rental.started_at)).total_seconds() / 60, 2)
        tx.repo(Rental).save(rental)
        booking = get(tx, Booking, rental.reservation_id)
        booking.status = "COMPLETED"
        tx.repo(Booking).save(booking)
        request = self.ctx.charging.current(tx, "SHARED", vehicle.id)
        if request and request.context == "RENTAL":
            require(request.hub_id == hub_id, "Xe đang sạc tại Hub khác.", "RESOURCE_CONFLICT")
            request.context, request.student_id, request.rental_session_id = "FLEET", None, None
            tx.repo(ChargeRequest).save(request)
        elif not request and vehicle.battery_percent <= 25:
            request = self.ctx.charging.ensure_low_battery(tx, vehicle)
        self.ctx.mobility.sync_vehicle(tx, vehicle)
        self.ctx.mobility.capacity_event(tx, hub_id)
        audit(
            tx,
            actor,
            "VEHICLE_RETURNED",
            rental,
            before,
            {"rental": data(rental), "vehicle": data(vehicle)},
        )
        return {
            "reservation": data(booking),
            "rental": data(rental),
            "vehicle": self.ctx.mobility.vehicle(tx, vehicle),
            "parking_space": data(space),
            "charging_request": data(request) if request else None,
        }

    def resume(self, tx, actor, rental_id):
        student(actor)
        rental = self.active_rental(tx, actor, rental_id)
        vehicle = get(tx, Vehicle, rental.vehicle_id)
        tx.lock(Vehicle, vehicle.id)
        require(vehicle.parking_space_id is not None, "Xe chưa đỗ tạm tại Hub.")
        self.ctx.charging.finish_departure(tx, "SHARED", vehicle.id, "RESUME_RENTAL")
        self.ctx.mobility.depart(tx, vehicle)
        self.ctx.mobility.sync_vehicle(tx, vehicle)
        audit(tx, actor, "RENTAL_RESUMED", rental, after={"vehicle": data(vehicle)})
        return {"rental": data(rental), "vehicle": self.ctx.mobility.vehicle(tx, vehicle)}

    def reserve_parking(
        self,
        tx,
        actor,
        private_vehicle_id,
        hub_id,
        end_time,
        start_time=None,
        parking_space_id=None,
    ):
        student(actor)
        private = get(tx, PrivateVehicle, private_vehicle_id)
        owner(actor, private.student_id)
        tx.lock(PrivateVehicle, private.id)
        start, end = interval(start_time, end_time, tx.now)
        require(
            not any(
                b.status in {"RESERVED", "CHECKED_IN"}
                and overlap(start, end, b.start_time, b.end_time)
                for b in tx.repo(ParkingBooking).list(private_vehicle_id=private.id)
            ),
            "Xe cá nhân đã có lịch đỗ trùng giờ.",
            "SCHEDULE_CONFLICT",
        )
        require(
            not any(
                s.vehicle_kind == "PRIVATE" and s.vehicle_id == private.id
                for s in tx.repo(Space).list()
            ),
            "Xe cá nhân đang đỗ. Vui lòng check-out trước khi đặt lượt mới.",
            "RESOURCE_CONFLICT",
        )
        choices = self.ctx.mobility.free_spaces(tx, hub_id, start, end)
        if parking_space_id:
            get(tx, Space, parking_space_id)
            choices = [s for s in choices if s.id == parking_space_id]
        require(bool(choices), "Không còn chỗ đỗ phù hợp trong khoảng giờ này.", "HUB_FULL")
        space = choices[0]
        tx.lock(Space, space.id)
        booking = ParkingBooking(
            new_id("PARK"),
            actor.id,
            private.id,
            hub_id,
            space.id,
            start,
            end,
            iso(parse(start) + timedelta(minutes=15)),
        )
        tx.repo(ParkingBooking).add(booking)
        self.ctx.mobility.sync_space(tx, space)
        audit(tx, actor, "PARKING_RESERVED", booking)
        self.ctx.mobility.capacity_event(tx, hub_id)
        return booking

    def linked_request(self, tx, parking_id):
        return next(iter(tx.repo(ChargeRequest).list(parking_reservation_id=parking_id)), None)

    def check_in(self, tx, actor, parking_id, internal=False):
        student(actor)
        booking = get(tx, ParkingBooking, parking_id)
        owner(actor, booking.student_id)
        require(
            internal or self.linked_request(tx, parking_id) is None,
            "Lịch liên kết cần check-in ở màn hình sạc.",
        )
        require(booking.status == "RESERVED", "Đơn đỗ không còn chờ nhận.")
        require(
            parse(booking.start_time) <= tx.now, "Chưa đến giờ check-in.", "BOOKING_NOT_STARTED"
        )
        require(
            tx.now < min(parse(booking.end_time), parse(booking.pickup_deadline)),
            "Đã quá hạn check-in.",
            "BOOKING_EXPIRED",
        )
        self.ctx.mobility.hub(tx, booking.hub_id, True)
        tx.lock(PrivateVehicle, booking.private_vehicle_id)
        tx.lock(Space, booking.parking_space_id)
        require(
            not any(
                s.vehicle_kind == "PRIVATE" and s.vehicle_id == booking.private_vehicle_id
                for s in tx.repo(Space).list()
            ),
            "Xe cá nhân đã đỗ tại một chỗ khác.",
            "RESOURCE_CONFLICT",
        )
        space = get(tx, Space, booking.parking_space_id)
        require(
            not space.vehicle_id
            and space.status != "Unavailable"
            and not any(i.target_parking_space_id == space.id for i in self.ctx.mobility.holds(tx)),
            "Chỗ đỗ hiện chưa thể tiếp nhận xe.",
            "RESOURCE_CONFLICT",
        )
        before = data(booking)
        space.vehicle_kind, space.vehicle_id, space.status = (
            "PRIVATE",
            booking.private_vehicle_id,
            "Occupied",
        )
        tx.repo(Space).save(space)
        booking.status, booking.checked_in_at = "CHECKED_IN", iso(tx.now)
        tx.repo(ParkingBooking).save(booking)
        audit(tx, actor, "PARKING_CHECKED_IN", booking, before)
        return {"reservation": data(booking), "space": data(space)}

    def cancel_parking(self, tx, actor, parking_id, expired=False, internal=False):
        booking = get(tx, ParkingBooking, parking_id)
        if not expired:
            student(actor)
            owner(actor, booking.student_id)
        require(
            internal or self.linked_request(tx, parking_id) is None,
            "Lịch liên kết cần hủy ở màn hình sạc.",
        )
        require(booking.status == "RESERVED", "Chỉ hủy được chỗ chưa check-in.")
        before = data(booking)
        booking.status = "EXPIRED" if expired else "CANCELLED"
        tx.repo(ParkingBooking).save(booking)
        self.ctx.mobility.sync_space(tx, get(tx, Space, booking.parking_space_id))
        audit(tx, actor, "PARKING_" + booking.status, booking, before)
        return data(booking)

    def check_out(self, tx, actor, parking_id):
        student(actor)
        booking = get(tx, ParkingBooking, parking_id)
        owner(actor, booking.student_id)
        require(booking.status == "CHECKED_IN", "Xe chưa check-in hoặc đã rời bãi.")
        tx.lock(PrivateVehicle, booking.private_vehicle_id)
        tx.lock(Space, booking.parking_space_id)
        self.ctx.charging.finish_departure(tx, "PRIVATE", booking.private_vehicle_id, "CHECK_OUT")
        before = data(booking)
        space = get(tx, Space, booking.parking_space_id)
        require(
            space.vehicle_kind == "PRIVATE" and space.vehicle_id == booking.private_vehicle_id,
            "Xe và chỗ đỗ không khớp.",
            "RESOURCE_CONFLICT",
        )
        booking.status, booking.checked_out_at = "COMPLETED", iso(tx.now)
        tx.repo(ParkingBooking).save(booking)
        space.vehicle_id = space.vehicle_kind = None
        self.ctx.mobility.sync_space(tx, space)
        audit(tx, actor, "PARKING_CHECKED_OUT", booking, before)
        return {"reservation": data(booking), "space": data(space)}

    def expire(self, tx, events):
        for booking in tx.repo(Booking).list(status="RESERVED"):
            if tx.now >= min(parse(booking.pickup_deadline), parse(booking.end_time)):
                self.cancel(tx, None, booking.id, expired=True)
                events.append(
                    {
                        "module": "P2",
                        "type": "VEHICLE_RESERVATION_EXPIRED",
                        "entity_id": booking.id,
                        "at": iso(tx.now),
                        "message": "Thu hồi xe chưa nhận đúng hạn.",
                        "details": {},
                    }
                )
        for booking in tx.repo(ParkingBooking).list(status="RESERVED"):
            if self.linked_request(tx, booking.id) is None and tx.now >= min(
                parse(booking.pickup_deadline), parse(booking.end_time)
            ):
                self.cancel_parking(tx, None, booking.id, expired=True)
                events.append(
                    {
                        "module": "P2",
                        "type": "PARKING_RESERVATION_EXPIRED",
                        "entity_id": booking.id,
                        "at": iso(tx.now),
                        "message": "Thu hồi chỗ chưa check-in.",
                        "details": {},
                    }
                )
