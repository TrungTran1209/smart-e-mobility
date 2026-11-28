"""File-backed databases: concurrent requests never share a test-only connection."""

from datetime import timedelta
import pytest
from fastapi.testclient import TestClient
from backend.app import create_app
from backend.shared.rules import parse, iso


@pytest.fixture
def campus(tmp_path):
    app = create_app(
        "sqlite:///" + (tmp_path / "test.sqlite").as_posix(),
        worker_enabled=False,
        demo_enabled=True,
    )
    with TestClient(app) as client:
        yield app, client


@pytest.fixture
def actors(campus):
    app, _ = campus
    clients = {}
    for name in ("student", "student2", "student3", "operator", "supervisor"):
        client = TestClient(app)
        response = client.post(
            "/api/v1/auth/login",
            json={"identifier": f"{name}@campus.demo", "password": "Campus@123"},
        )
        assert response.status_code == 200, response.text
        clients[name] = client
    yield clients
    for client in clients.values():
        client.close()


def read(client, path):
    response = client.get("/api/v1" + path)
    assert response.status_code == 200, response.text
    return response.json()["data"]


def post(client, path, body=None, expected=200):
    response = (
        client.post("/api/v1" + path, json=body)
        if body is not None
        else client.post("/api/v1" + path)
    )
    assert response.status_code == expected, response.text
    return response.json()["data"]


def patch(client, path, body, expected=200):
    response = client.patch("/api/v1" + path, json=body)
    assert response.status_code == expected, response.text
    return response.json()["data"]


def at(client, minutes):
    return iso(parse(client.get("/health").json()["campus_time"]) + timedelta(minutes=minutes))


def reserve(client, vehicle="EV-001", **extra):
    return post(
        client,
        "/reservations/vehicles",
        {"vehicle_id": vehicle, "end_time": at(client, 60), **extra},
        expected=201,
    )
