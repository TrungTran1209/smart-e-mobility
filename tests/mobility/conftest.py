from copy import deepcopy

import pytest
from fastapi.testclient import TestClient

from backend.mobility import main as mobility_api


@pytest.fixture
def client(monkeypatch):
    """Give each test a fresh copy of the in-memory demo state."""
    monkeypatch.setattr(mobility_api, "hubs", deepcopy(mobility_api.hubs))
    monkeypatch.setattr(mobility_api, "vehicles", deepcopy(mobility_api.vehicles))
    monkeypatch.setattr(mobility_api, "spaces", deepcopy(mobility_api.spaces))
    with TestClient(mobility_api.app) as test_client:
        yield test_client
