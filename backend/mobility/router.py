"""HTTP endpoints owned by mobility; business rules are in service.py."""

from backend.mobility.models import Hub, Space, Vehicle
from backend.mobility.schemas import MaintenanceInput
from backend.shared.common import get
from backend.shared.http import Actor, Ctx, read, write
from backend.shared.rules import data, interval, require
from fastapi import APIRouter
from typing import Literal

router = APIRouter(tags=["mobility"])


@router.get("/api/v1/mobility/hubs")
def hubs(user: Actor, ctx: Ctx, search: str = ""):
    return read(ctx, lambda tx: ctx.mobility.catalog(tx, user, search))


@router.get("/api/v1/mobility/hubs/{hub_id}")
def hub(hub_id: str, user: Actor, ctx: Ctx):
    return read(
        ctx,
        lambda tx: {
            **data(ctx.mobility.hub(tx, hub_id)),
            "capacity": ctx.mobility.capacity(tx, hub_id),
        },
    )


@router.get("/api/v1/mobility/hubs/{hub_id}/capacity")
def capacity(hub_id: str, user: Actor, ctx: Ctx):
    return read(ctx, lambda tx: ctx.mobility.capacity(tx, hub_id))


@router.get("/api/v1/mobility/hubs/{hub_id}/vehicles")
def vehicles(
    hub_id: str,
    user: Actor,
    ctx: Ctx,
    available_only: bool = False,
    type: Literal["BIKE", "MOTORBIKE"] | None = None,
):
    return read(
        ctx,
        lambda tx: [
            ctx.mobility.vehicle(tx, v)
            for v in tx.repo(Vehicle).list(hub_id=get(tx, Hub, hub_id).id)
            if (not type or v.type == type) and (not available_only or ctx.mobility.rentable(tx, v))
        ],
    )


@router.get("/api/v1/mobility/vehicles/{vehicle_id}")
def vehicle(vehicle_id: str, user: Actor, ctx: Ctx):
    return read(ctx, lambda tx: ctx.mobility.vehicle(tx, get(tx, Vehicle, vehicle_id)))


@router.get("/api/v1/mobility/vehicles/{vehicle_id}/availability")
def availability(
    vehicle_id: str,
    user: Actor,
    ctx: Ctx,
    start_time: str | None = None,
    end_time: str | None = None,
):
    require(
        bool(start_time) == bool(end_time), "Cần cả hai mốc thời gian.", "VALIDATION_ERROR", 422
    )

    def calculate(tx):
        a, b = interval(start_time, end_time, tx.now) if end_time else (None, None)
        available = ctx.mobility.rentable(tx, get(tx, Vehicle, vehicle_id), a, b)
        return {
            "vehicle_id": vehicle_id,
            "available": available,
            "reasons": [] if available else ["Xe không đủ điều kiện hoặc có lịch xung đột."],
        }

    return read(ctx, calculate)


@router.get("/api/v1/mobility/hubs/{hub_id}/parking-spaces")
def spaces(hub_id: str, user: Actor, ctx: Ctx):
    return read(
        ctx, lambda tx: [data(s) for s in tx.repo(Space).list(hub_id=get(tx, Hub, hub_id).id)]
    )


@router.get("/api/v1/mobility/hubs/{hub_id}/alternatives")
def alternatives(
    hub_id: str,
    user: Actor,
    ctx: Ctx,
    intent: Literal["pickup", "return", "charging"] = "pickup",
):
    return read(ctx, lambda tx: ctx.mobility.alternatives(tx, hub_id, intent))


@router.patch("/api/v1/mobility/vehicles/{entity_id}/maintenance")
def vehicle_maintenance(entity_id: str, body: MaintenanceInput, user: Actor, ctx: Ctx):
    return write(
        ctx,
        lambda tx: ctx.mobility.maintenance(tx, user, "vehicle", entity_id, **body.model_dump()),
    )


@router.patch("/api/v1/mobility/parking-spaces/{entity_id}/maintenance")
def space_maintenance(entity_id: str, body: MaintenanceInput, user: Actor, ctx: Ctx):
    return write(
        ctx,
        lambda tx: ctx.mobility.maintenance(tx, user, "space", entity_id, **body.model_dump()),
    )
