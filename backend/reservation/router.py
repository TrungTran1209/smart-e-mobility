"""HTTP endpoints owned by reservation; business rules are in service.py."""

import os
from backend.mobility.models import Vehicle
from backend.reservation.auth import public_user
from backend.reservation.models import Booking, ParkingBooking, Rental
from backend.reservation.schemas import (
    BookingInput,
    LoginInput,
    ParkingInput,
    RegisterInput,
    ReturnInput,
)
from backend.shared.common import get
from backend.shared.http import Actor, COOKIE, Ctx, own_list, owned, read, write
from backend.shared.rules import data, interval
from fastapi import APIRouter, Request, Response
from typing import Literal

router = APIRouter(tags=["reservation"])


@router.post("/api/v1/auth/register", status_code=201)
def register(body: RegisterInput, ctx: Ctx):
    return write(ctx, lambda tx: ctx.auth.register(tx, **body.model_dump()))


@router.post("/api/v1/auth/login")
def login(body: LoginInput, response: Response, ctx: Ctx):
    result = ctx.command(lambda tx: ctx.auth.login(tx, **body.model_dump()))
    response.set_cookie(
        COOKIE,
        result["token"],
        max_age=43200,
        httponly=True,
        samesite="lax",
        secure=os.getenv("COOKIE_SECURE", "false").lower() == "true",
        path="/",
    )
    return {"data": result["user"]}


@router.get("/api/v1/auth/me")
def me(user: Actor):
    return {"data": public_user(user)}


@router.post("/api/v1/auth/logout")
def logout(request: Request, response: Response, user: Actor, ctx: Ctx):
    result = write(ctx, lambda tx: ctx.auth.logout(tx, user, request.cookies.get(COOKIE)))
    response.delete_cookie(COOKIE, path="/")
    return result


@router.get("/api/v1/reservations/vehicle-options")
def options(
    hub_id: str,
    end_time: str,
    user: Actor,
    ctx: Ctx,
    start_time: str | None = None,
    type: Literal["BIKE", "MOTORBIKE"] | None = None,
):
    return read(ctx, lambda tx: ctx.reservation.options(tx, hub_id, end_time, start_time, type))


@router.post("/api/v1/reservations/vehicles", status_code=201)
def create_booking(body: BookingInput, user: Actor, ctx: Ctx):
    return write(ctx, lambda tx: ctx.reservation.create(tx, user, **body.model_dump()))


@router.get("/api/v1/reservations/vehicles")
def bookings(user: Actor, ctx: Ctx, status: str | None = None):
    return read(
        ctx,
        lambda tx: [
            data(r) for r in own_list(tx, user, Booking) if not status or r.status == status
        ],
    )


@router.get("/api/v1/reservations/vehicles/{entity_id}")
def booking(entity_id: str, user: Actor, ctx: Ctx):
    return read(ctx, lambda tx: data(owned(tx, user, Booking, entity_id)))


@router.post("/api/v1/reservations/vehicles/{entity_id}/cancel")
def cancel_booking(entity_id: str, user: Actor, ctx: Ctx):
    return write(ctx, lambda tx: ctx.reservation.cancel(tx, user, entity_id))


@router.post("/api/v1/reservations/vehicles/{entity_id}/pickup")
def pickup(entity_id: str, user: Actor, ctx: Ctx):
    return write(ctx, lambda tx: ctx.reservation.pickup(tx, user, entity_id))


@router.get("/api/v1/rental-sessions")
def rentals(user: Actor, ctx: Ctx):
    return read(ctx, lambda tx: [data(r) for r in own_list(tx, user, Rental)])


@router.get("/api/v1/rental-sessions/{entity_id}")
def rental(entity_id: str, user: Actor, ctx: Ctx):
    return read(
        ctx,
        lambda tx: {
            "rental": data(owned(tx, user, Rental, entity_id)),
            "vehicle": ctx.mobility.vehicle(
                tx, get(tx, Vehicle, get(tx, Rental, entity_id).vehicle_id)
            ),
        },
    )


@router.post("/api/v1/rental-sessions/{entity_id}/resume")
def resume(entity_id: str, user: Actor, ctx: Ctx):
    return write(ctx, lambda tx: ctx.reservation.resume(tx, user, entity_id))


@router.post("/api/v1/rental-sessions/{entity_id}/return")
def return_vehicle(entity_id: str, body: ReturnInput, user: Actor, ctx: Ctx):
    return write(
        ctx, lambda tx: ctx.reservation.return_vehicle(tx, user, entity_id, **body.model_dump())
    )


@router.get("/api/v1/reservations/parking-options")
def parking_options(
    hub_id: str, end_time: str, user: Actor, ctx: Ctx, start_time: str | None = None
):
    def calculate(tx):
        a, b = interval(start_time, end_time, tx.now)
        return [data(s) for s in ctx.mobility.free_spaces(tx, hub_id, a, b)]

    return read(ctx, calculate)


@router.post("/api/v1/reservations/parking", status_code=201)
def park_reserve(body: ParkingInput, user: Actor, ctx: Ctx):
    return write(
        ctx, lambda tx: data(ctx.reservation.reserve_parking(tx, user, **body.model_dump()))
    )


@router.get("/api/v1/reservations/parking")
def park_bookings(user: Actor, ctx: Ctx):
    return read(ctx, lambda tx: [data(r) for r in own_list(tx, user, ParkingBooking)])


@router.get("/api/v1/reservations/parking/{entity_id}")
def park_booking(entity_id: str, user: Actor, ctx: Ctx):
    return read(ctx, lambda tx: data(owned(tx, user, ParkingBooking, entity_id)))


@router.post("/api/v1/reservations/parking/{entity_id}/check-in")
def park_in(entity_id: str, user: Actor, ctx: Ctx):
    return write(ctx, lambda tx: ctx.reservation.check_in(tx, user, entity_id))


@router.post("/api/v1/reservations/parking/{entity_id}/check-out")
def park_out(entity_id: str, user: Actor, ctx: Ctx):
    return write(ctx, lambda tx: ctx.reservation.check_out(tx, user, entity_id))


@router.post("/api/v1/reservations/parking/{entity_id}/cancel")
def park_cancel(entity_id: str, user: Actor, ctx: Ctx):
    return write(ctx, lambda tx: ctx.reservation.cancel_parking(tx, user, entity_id))
