from copy import deepcopy

import pytest
from fastapi.testclient import TestClient

from backend.mobility import main as mobility_api
from backend.mobility import repository


@pytest.fixture
def client(monkeypatch):
    """Give each test a fresh copy of the in-memory demo state."""
    fresh_hubs = deepcopy(repository.hubs)
    fresh_vehicles = deepcopy(repository.vehicles)
    fresh_spaces = deepcopy(repository.spaces)
    monkeypatch.setattr(repository, "hubs", fresh_hubs)
    monkeypatch.setattr(repository, "vehicles", fresh_vehicles)
    monkeypatch.setattr(repository, "spaces", fresh_spaces)
    monkeypatch.setattr(mobility_api, "hubs", fresh_hubs)
    monkeypatch.setattr(mobility_api, "vehicles", fresh_vehicles)
    monkeypatch.setattr(mobility_api, "spaces", fresh_spaces)
    with TestClient(
        mobility_api.app,
        headers={"X-Actor-Id": "OP-TEST", "X-Actor-Role": "OPERATOR"},
    ) as test_client:
        yield test_client
