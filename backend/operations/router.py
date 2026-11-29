"""HTTP endpoints owned by operations; business rules are in service.py."""

from backend.operations.models import Incident, Plan
from backend.operations.schemas import (
    AnalysisInput,
    IncidentAction,
    IncidentInput,
    PlanAction,
    PlanInput,
    StudentIncidentInput,
    TransferInput,
)
from backend.reservation.auth import public_user
from backend.reservation.models import User
from backend.shared.common import get, staff, student
from backend.shared.http import Actor, Ctx, read, write
from backend.shared.models import Audit
from backend.shared.rules import data
from fastapi import APIRouter, Response

router = APIRouter(tags=["operations"])


@router.get("/api/v1/operations/users")
def users(user: Actor, ctx: Ctx):
    staff(user)
    return read(
        ctx, lambda tx: [public_user(u) for u in tx.repo(User).list() if u.role != "STUDENT"]
    )


@router.get("/api/v1/operations/user-directory")
def user_directory(
    user: Actor,
    ctx: Ctx,
    search: str = "",
    role: str | None = None,
):
    return read(ctx, lambda tx: ctx.operations.user_directory(tx, user, search, role))


@router.get("/api/v1/operations/network/overview")
def overview(user: Actor, ctx: Ctx):
    return read(ctx, lambda tx: ctx.operations.dashboard(tx, user))


@router.get("/api/v1/operations/hubs/{hub_id}/status")
def operational_hub(hub_id: str, user: Actor, ctx: Ctx):
    return read(ctx, lambda tx: ctx.operations.hub_detail(tx, user, hub_id))


@router.get("/api/v1/operations/incidents")
def incidents(
    user: Actor,
    ctx: Ctx,
    hub_id: str | None = None,
    status: str | None = None,
    severity: str | None = None,
):
    staff(user)
    return read(
        ctx,
        lambda tx: [
            data(i)
            for i in tx.repo(Incident).list()
            if (not hub_id or i.hub_id == hub_id)
            and (not status or i.status == status)
            and (not severity or i.severity == severity)
        ],
    )


@router.post("/api/v1/operations/incidents")
def incident_create(body: IncidentInput, response: Response, user: Actor, ctx: Ctx):
    staff(user)
    incident, created = ctx.command(
        lambda tx: ctx.operations.report_incident(tx, user, body.model_dump())
    )
    response.status_code = 201 if created else 200
    return {"data": data(incident)}


@router.post("/api/v1/operations/student-incidents")
def student_incident_create(body: StudentIncidentInput, response: Response, user: Actor, ctx: Ctx):
    student(user)
    payload = {**body.model_dump(), "severity": "MEDIUM"}
    incident, created = ctx.command(lambda tx: ctx.operations.report_incident(tx, user, payload))
    response.status_code = 201 if created else 200
    return {"data": data(incident)}


@router.get("/api/v1/operations/incidents/{entity_id}")
def incident_detail(entity_id: str, user: Actor, ctx: Ctx):
    staff(user)
    return read(ctx, lambda tx: data(get(tx, Incident, entity_id)))


@router.post("/api/v1/operations/incidents/{entity_id}/actions")
def incident_action(entity_id: str, body: IncidentAction, user: Actor, ctx: Ctx):
    return write(
        ctx, lambda tx: ctx.operations.incident_action(tx, user, entity_id, **body.model_dump())
    )


@router.post("/api/v1/operations/redistribution/recommendations")
def recommendations(body: AnalysisInput, user: Actor, ctx: Ctx):
    return read(ctx, lambda tx: ctx.operations.analyze(tx, user, body.horizon_minutes))


@router.get("/api/v1/operations/redistribution-plans")
def plans(user: Actor, ctx: Ctx):
    staff(user)
    return read(ctx, lambda tx: [ctx.operations.plan_payload(tx, p) for p in tx.repo(Plan).list()])


@router.post("/api/v1/operations/redistribution-plans", status_code=201)
def plan_create(body: PlanInput, user: Actor, ctx: Ctx):
    return write(ctx, lambda tx: ctx.operations.create_plan(tx, user, **body.model_dump()))


@router.get("/api/v1/operations/redistribution-plans/{entity_id}")
def plan_detail(entity_id: str, user: Actor, ctx: Ctx):
    staff(user)
    return read(ctx, lambda tx: ctx.operations.plan_payload(tx, get(tx, Plan, entity_id)))


@router.patch("/api/v1/operations/redistribution-plans/{entity_id}")
def plan_edit(entity_id: str, body: PlanInput, user: Actor, ctx: Ctx):
    return write(ctx, lambda tx: ctx.operations.edit_plan(tx, user, entity_id, **body.model_dump()))


@router.post("/api/v1/operations/redistribution-plans/{entity_id}/actions")
def plan_action(entity_id: str, body: PlanAction, user: Actor, ctx: Ctx):
    return write(ctx, lambda tx: ctx.operations.plan_action(tx, user, entity_id, body.action))


@router.patch("/api/v1/operations/redistribution-plans/{plan_id}/items/{item_id}")
def item_action(plan_id: str, item_id: str, body: TransferInput, user: Actor, ctx: Ctx):
    return write(
        ctx,
        lambda tx: ctx.operations.transfer_action(tx, user, plan_id, item_id, **body.model_dump()),
    )


@router.get("/api/v1/operations/audit-logs")
def audits(
    user: Actor,
    ctx: Ctx,
    entity_type: str | None = None,
    entity_id: str | None = None,
    actor_id: str | None = None,
):
    staff(user)
    return read(
        ctx,
        lambda tx: [
            data(r)
            for r in tx.repo(Audit).list()
            if (not entity_type or r.entity_type == entity_type)
            and (not entity_id or r.entity_id == entity_id)
            and (not actor_id or r.actor_id == actor_id)
        ][-300:][::-1],
    )
