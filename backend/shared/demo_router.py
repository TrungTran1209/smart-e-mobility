"""HTTP endpoints owned by shared; business rules are in service.py."""

from backend.shared.http import Actor, Ctx, read
from backend.shared.schemas import AdvanceInput, RaceInput
from fastapi import APIRouter

router = APIRouter(tags=["shared"])


@router.get("/api/v1/demo/clock")
def clock(user: Actor, ctx: Ctx):
    ctx.demo_guard(user)
    return read(ctx, ctx.clock_state)


@router.post("/api/v1/demo/clock/advance")
def advance(body: AdvanceInput, user: Actor, ctx: Ctx):
    return {"data": ctx.advance(user, body.minutes)}


@router.post("/api/v1/demo/concurrency-race")
def race(body: RaceInput, user: Actor, ctx: Ctx):
    return {"data": ctx.race(user, body.vehicle_id)}


@router.post("/api/v1/demo/reset")
def reset(user: Actor, ctx: Ctx):
    return {"data": ctx.reset(user)}
