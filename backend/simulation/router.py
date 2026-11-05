"""FastAPI router for P4 What-if Simulation endpoints (/api/v1/simulations/...)."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Query, Response, status
from fastapi.responses import JSONResponse, PlainTextResponse
from sqlalchemy.orm import Session

from backend.shared.auth import ActorContext, require_permission
from backend.shared.database import get_db
from backend.simulation.schemas import (
    CreatePlanFromRecommendationRequest,
    SimulationCancelRequest,
    SimulationCreateRequest,
    SimulationDecisionCreateRequest,
)
from backend.simulation.service import SimulationService

router = APIRouter(prefix="/api/v1/simulations", tags=["simulations"])

simulation_service = SimulationService()


@router.get("/templates")
def get_simulation_templates(
    _actor: ActorContext = Depends(require_permission("simulation:read")),
) -> list[dict[str, Any]]:
    return simulation_service.list_templates()


@router.get("")
def list_simulations(
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
    _actor: ActorContext = Depends(require_permission("simulation:read")),
) -> list[dict[str, Any]]:
    return simulation_service.list_runs(db=db, limit=limit)


@router.post("", status_code=status.HTTP_202_ACCEPTED)
def create_and_run_simulation(
    req: SimulationCreateRequest,
    db: Session = Depends(get_db),
    actor: ActorContext = Depends(require_permission("simulation:run")),
) -> dict[str, Any]:
    return simulation_service.create_and_run_simulation(db=db, req=req, actor=actor)


@router.get("/{run_id}")
def get_simulation_run(
    run_id: str,
    db: Session = Depends(get_db),
    _actor: ActorContext = Depends(require_permission("simulation:read")),
) -> dict[str, Any]:
    return simulation_service.get_run(db=db, run_id=run_id)


@router.get("/{run_id}/results")
def get_simulation_results(
    run_id: str,
    db: Session = Depends(get_db),
    _actor: ActorContext = Depends(require_permission("simulation:read")),
) -> dict[str, Any]:
    return simulation_service.get_run_results(db=db, run_id=run_id)


@router.post("/{run_id}/cancel")
def cancel_simulation_run(
    run_id: str,
    req: SimulationCancelRequest,
    db: Session = Depends(get_db),
    actor: ActorContext = Depends(require_permission("simulation:run")),
) -> dict[str, Any]:
    return simulation_service.cancel_run(db=db, run_id=run_id, req=req, actor=actor)


@router.post("/{run_id}/decisions", status_code=status.HTTP_201_CREATED)
def save_simulation_decision(
    run_id: str,
    req: SimulationDecisionCreateRequest,
    db: Session = Depends(get_db),
    actor: ActorContext = Depends(require_permission("simulation:run")),
) -> dict[str, Any]:
    return simulation_service.save_decision(db=db, run_id=run_id, req=req, actor=actor)


@router.post(
    "/{run_id}/recommendations/{recommendation_id}/create-plan-draft",
    status_code=status.HTTP_201_CREATED,
)
def create_plan_draft_from_simulation(
    run_id: str,
    recommendation_id: str,
    req: CreatePlanFromRecommendationRequest,
    db: Session = Depends(get_db),
    actor: ActorContext = Depends(require_permission("redistribution:write")),
) -> dict[str, Any]:
    return simulation_service.create_plan_draft_from_recommendation(
        db=db, run_id=run_id, recommendation_id=recommendation_id, req=req, actor=actor
    )


@router.get("/{run_id}/export")
def export_simulation_report(
    run_id: str,
    format: str = Query(default="json", description="json | csv | markdown"),
    db: Session = Depends(get_db),
    _actor: ActorContext = Depends(require_permission("simulation:read")),
) -> Response:
    media_type, filename, content = simulation_service.export_report(
        db=db, run_id=run_id, fmt=format
    )
    headers = {"Content-Disposition": f'attachment; filename="{filename}"'}
    if media_type == "application/json":
        return JSONResponse(content=content, headers=headers)
    return PlainTextResponse(content=content, media_type=media_type, headers=headers)

