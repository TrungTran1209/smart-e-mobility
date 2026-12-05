"""HTTP endpoints owned by simulation; business rules are in service.py."""

import json
from backend.shared.common import get, staff
from backend.shared.http import Actor, Ctx, read
from backend.shared.rules import require
from backend.simulation.engine import SCENARIOS
from backend.simulation.models import SimulationRun
from backend.simulation.schemas import SimulationInput
from fastapi import APIRouter, Response

router = APIRouter(tags=["simulation"])


@router.get("/api/v1/simulations/templates")
def templates(user: Actor):
    staff(user)
    return {
        "data": [
            {"scenario_type": k, "title": title, "default_parameters": p}
            for k, (title, p) in SCENARIOS.items()
        ]
    }


@router.get("/api/v1/simulations/compare")
def compare(run_a: str, run_b: str, user: Actor, ctx: Ctx):
    return read(ctx, lambda tx: ctx.simulation.comparison(tx, user, run_a, run_b))


@router.post("/api/v1/simulations", status_code=201)
def run(body: SimulationInput, user: Actor, ctx: Ctx):
    return {"data": ctx.simulation.create(user, body.model_dump())}


@router.get("/api/v1/simulations")
def runs(user: Actor, ctx: Ctx):
    staff(user)
    return read(
        ctx,
        lambda tx: [ctx.simulation.public_run(r) for r in tx.repo(SimulationRun).list()][::-1],
    )


@router.get("/api/v1/simulations/{entity_id}")
def run_detail(entity_id: str, user: Actor, ctx: Ctx):
    staff(user)
    return read(ctx, lambda tx: ctx.simulation.public_run(get(tx, SimulationRun, entity_id)))


@router.get("/api/v1/simulations/{entity_id}/results")
def run_results(entity_id: str, user: Actor, ctx: Ctx):
    staff(user)

    def calculate(tx):
        run = get(tx, SimulationRun, entity_id)
        require(run.status == "COMPLETED", "Lượt mô phỏng chưa có kết quả hợp lệ.")
        return run.result

    return read(ctx, calculate)


@router.get("/api/v1/simulations/{entity_id}/export")
def run_export(entity_id: str, user: Actor, ctx: Ctx):
    staff(user)
    with ctx.db.read() as tx:
        run = get(tx, SimulationRun, entity_id)
        return Response(
            json.dumps(
                {"run": ctx.simulation.public_run(run), "result": run.result},
                ensure_ascii=False,
                allow_nan=False,
            ),
            media_type="application/json",
            headers={"Content-Disposition": f'attachment; filename="{run.id}.json"'},
        )


@router.post("/api/v1/simulations/{entity_id}/create-plan-drafts")
def run_drafts(entity_id: str, response: Response, user: Actor, ctx: Ctx):
    result = ctx.command(lambda tx: ctx.simulation.drafts(tx, user, entity_id))
    response.status_code = 201 if result.pop("created") else 200
    return {"data": result}
