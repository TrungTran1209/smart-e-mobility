"""Unified Smart E-Mobility Hub REST API (Modular Monolith: P1 Mobility + P4 Operations & Simulation)."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.mobility.router import router as mobility_router
from backend.operations.router import router as operations_router
from backend.operations.seed_p4 import seed_initial_p4_data
from backend.shared.campus_loader import load_campus_demo_extension
from backend.shared.database import SessionLocal, init_db
from backend.simulation.router import router as simulation_router
from config.settings import settings


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """Initialize P4 database schema, campus demo seed extension, and initial P4 incidents."""
    init_db()
    if settings.enable_campus_demo_extension:
        load_campus_demo_extension()
    with SessionLocal() as db:
        seed_initial_p4_data(db)
    yield


def create_app() -> FastAPI:
    application = FastAPI(
        title="Smart E-Mobility Hub — Modular Monolith API",
        version="1.0.0",
        description=(
            "Unified API integrating P1 (Mobility Hub & Vehicle) and P4 "
            "(Network Operations, Incident Management, Redistribution & Isolated What-if Simulation)."
        ),
        lifespan=lifespan,
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=[
            "http://localhost:5173",
            "http://127.0.0.1:5173",
            "http://localhost:4173",
            "http://127.0.0.1:4173",
        ],
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Content-Type", "X-Actor-Id", "X-Actor-Name", "X-Actor-Role"],
    )

    application.include_router(mobility_router)
    application.include_router(operations_router)
    application.include_router(simulation_router)

    @application.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok", "modules": "mobility,operations,simulation"}

    return application


app = create_app()

