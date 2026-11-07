"""Shared pytest fixtures for P4 Operations, Simulation, and Integration tests.

Guarantees complete isolation between tests and preserves P1's baseline p1_seed.json
so tests/mobility/* and tests/operations|simulation|integration/* run together cleanly.
"""

from __future__ import annotations

from copy import deepcopy

import pytest
from fastapi.testclient import TestClient

from backend.main import create_app
from backend.mobility import main as mobility_main
from backend.mobility import repository as p1_repo
from backend.operations import router as ops_router
from backend.operations.dashboard_service import OperationsDashboardService
from backend.operations.incident_service import IncidentService
from backend.operations.redistribution_service import RedistributionService
from backend.shared import database as shared_db
from backend.simulation import router as sim_router
from backend.simulation.service import SimulationService

# Ensure baseline P1 seed is loaded once before snapshotting clean baseline
p1_repo.seed()
_BASELINE_HUBS = deepcopy(p1_repo.hubs)
_BASELINE_VEHICLES = deepcopy(p1_repo.vehicles)
_BASELINE_SPACES = deepcopy(p1_repo.spaces)


@pytest.fixture
def p4_client(monkeypatch: pytest.MonkeyPatch):
    """Isolated TestClient backed by an in-memory SQLite DB and fresh 5-hub campus state."""
    fresh_hubs = deepcopy(_BASELINE_HUBS)
    fresh_vehicles = deepcopy(_BASELINE_VEHICLES)
    fresh_spaces = deepcopy(_BASELINE_SPACES)

    monkeypatch.setattr(p1_repo, "hubs", fresh_hubs)
    monkeypatch.setattr(p1_repo, "vehicles", fresh_vehicles)
    monkeypatch.setattr(p1_repo, "spaces", fresh_spaces)
    monkeypatch.setattr(mobility_main, "hubs", fresh_hubs)
    monkeypatch.setattr(mobility_main, "vehicles", fresh_vehicles)
    monkeypatch.setattr(mobility_main, "spaces", fresh_spaces)

    # Rebind SQLAlchemy to a clean in-memory SQLite database per test
    shared_db.reconfigure_database("sqlite:///:memory:")

    # Reset router services to clean default adapters
    monkeypatch.setattr(ops_router, "dashboard_service", OperationsDashboardService())
    monkeypatch.setattr(ops_router, "incident_service", IncidentService())
    monkeypatch.setattr(ops_router, "redistribution_service", RedistributionService())
    monkeypatch.setattr(sim_router, "simulation_service", SimulationService())

    app = create_app()
    with TestClient(
        app,
        headers={"X-Actor-Id": "OP-TEST", "X-Actor-Role": "OPERATOR"},
    ) as client:
        yield client

