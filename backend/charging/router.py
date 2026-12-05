"""HTTP endpoints owned by charging; business rules are in service.py."""

from backend.charging.models import ChargeRequest, ChargeSession, Point
from backend.charging.schemas import (
    CheckInInput,
    InstantInput,
    PointInput,
    PriorityInput,
    ScheduledInput,
)
from backend.mobility.models import Hub
from backend.reservation.models import PrivateVehicle
from backend.reservation.schemas import PrivateInput
from backend.shared.common import audit, get, new_id, student
from backend.shared.http import Actor, Ctx, own_list, read, write
from backend.shared.rules import data, interval, parse, require
from fastapi import APIRouter, Query

router = APIRouter(tags=["charging"])


@router.get("/api/v1/charging/private-vehicles")
def private_vehicles(user: Actor, ctx: Ctx):
    return read(ctx, lambda tx: [data(v) for v in own_list(tx, user, PrivateVehicle)])


@router.post("/api/v1/charging/private-vehicles", status_code=201)
def add_private(body: PrivateInput, user: Actor, ctx: Ctx):
    student(user)

    def create(tx):
        private = PrivateVehicle(
            new_id("PEV"), user.id, body.plate_or_label.strip(), body.battery_percent
        )
        require(bool(private.plate_or_label), "Cần nhãn nhận dạng xe.", "VALIDATION_ERROR", 422)
        tx.repo(PrivateVehicle).add(private)
        audit(tx, user, "PRIVATE_VEHICLE_DECLARED", private)
        return data(private)

    return write(ctx, create)


@router.get("/api/v1/charging/hubs/{hub_id}/points")
def points(hub_id: str, user: Actor, ctx: Ctx):
    return read(
        ctx, lambda tx: [data(p) for p in tx.repo(Point).list(hub_id=get(tx, Hub, hub_id).id)]
    )


@router.get("/api/v1/charging/hubs/{hub_id}/availability")
def charging_availability(
    hub_id: str, end_time: str, user: Actor, ctx: Ctx, start_time: str | None = None
):
    def calculate(tx):
        ctx.mobility.hub(tx, hub_id, True)
        a, b = interval(start_time, end_time, tx.now)
        points = ctx.charging.schedule_points(tx, hub_id, a, b)
        spaces = ctx.mobility.free_spaces(tx, hub_id, a, b)
        return {
            "points": [data(p) for p in points],
            "parking_space_ids": [s.id for s in spaces],
            "pair_available": bool(points and spaces),
        }

    return read(ctx, calculate)


@router.get("/api/v1/charging/hubs/{hub_id}/schedule")
def schedule(
    hub_id: str, user: Actor, ctx: Ctx, from_time: str = Query(alias="from"), to: str = Query()
):
    from backend.shared.rules import overlap

    require(parse(from_time) < parse(to), "Khoảng giờ không hợp lệ.", "VALIDATION_ERROR", 422)
    return read(
        ctx,
        lambda tx: [
            {
                "request_id": (r.id if user.role != "STUDENT" or r.student_id == user.id else None),
                "charging_point_id": r.charging_point_id,
                "start_time": r.start_time,
                "end_time": r.end_time,
                "is_mine": r.student_id == user.id,
                "message": r.message,
            }
            for r in tx.repo(ChargeRequest).list(hub_id=hub_id)
            if r.start_time
            and r.status in {"SCHEDULED", "ACTIVE"}
            and overlap(from_time, to, r.start_time, r.end_time)
        ],
    )


@router.post("/api/v1/charging/requests", status_code=201)
def charging_request(body: InstantInput, user: Actor, ctx: Ctx):
    return write(
        ctx,
        lambda tx: ctx.charging.result(
            tx, ctx.charging.create_instant(tx, user, **body.model_dump())
        ),
    )


@router.post("/api/v1/charging/scheduled-requests", status_code=201)
def charging_schedule(body: ScheduledInput, user: Actor, ctx: Ctx):
    return write(ctx, lambda tx: ctx.charging.scheduled(tx, user, **body.model_dump()))


@router.get("/api/v1/charging/requests")
def charging_requests(user: Actor, ctx: Ctx, hub_id: str | None = None, status: str | None = None):
    return read(
        ctx,
        lambda tx: [
            ctx.charging.serialize(tx, r)
            for r in own_list(tx, user, ChargeRequest)
            if (not hub_id or r.hub_id == hub_id) and (not status or r.status == status)
        ],
    )


@router.get("/api/v1/charging/requests/{entity_id}")
def request_detail(entity_id: str, user: Actor, ctx: Ctx):
    def calculate(tx):
        r = get(tx, ChargeRequest, entity_id)
        ctx.charging.authorize(user, r)
        return ctx.charging.result(tx, r)

    return read(ctx, calculate)


@router.post("/api/v1/charging/requests/{entity_id}/check-in")
def charge_in(entity_id: str, body: CheckInInput, user: Actor, ctx: Ctx):
    return write(ctx, lambda tx: ctx.charging.check_in(tx, user, entity_id, body.battery_percent))


@router.post("/api/v1/charging/requests/{entity_id}/cancel")
def charge_cancel(entity_id: str, user: Actor, ctx: Ctx):
    return write(ctx, lambda tx: ctx.charging.cancel(tx, user, entity_id))


@router.post("/api/v1/charging/requests/{entity_id}/stop")
def charge_stop(entity_id: str, user: Actor, ctx: Ctx):
    return write(ctx, lambda tx: ctx.charging.stop(tx, user, entity_id))


@router.patch("/api/v1/charging/requests/{entity_id}/priority")
def charge_priority(entity_id: str, body: PriorityInput, user: Actor, ctx: Ctx):
    return write(ctx, lambda tx: ctx.charging.override(tx, user, entity_id, body.operator_override))


@router.patch("/api/v1/charging/points/{entity_id}/status")
def charge_point(entity_id: str, body: PointInput, user: Actor, ctx: Ctx):
    return write(ctx, lambda tx: ctx.charging.point_status(tx, user, entity_id, body.status))


@router.get("/api/v1/charging/hubs/{hub_id}/queue")
def queue(hub_id: str, user: Actor, ctx: Ctx):
    return read(
        ctx,
        lambda tx: [
            {
                "position": n,
                "request_id": (r.id if user.role != "STUDENT" or r.student_id == user.id else None),
                "is_mine": r.student_id == user.id,
                **ctx.charging.priority_info(tx, r),
            }
            for n, r in enumerate(ctx.charging.ordered_queue(tx, hub_id), 1)
        ],
    )


@router.get("/api/v1/charging/sessions/{entity_id}")
def charge_session(entity_id: str, user: Actor, ctx: Ctx):
    def calculate(tx):
        session = get(tx, ChargeSession, entity_id)
        ctx.charging.authorize(user, get(tx, ChargeRequest, session.request_id))
        return data(session)

    return read(ctx, calculate)
