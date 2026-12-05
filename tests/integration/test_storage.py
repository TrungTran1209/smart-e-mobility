import pytest
from fastapi.testclient import TestClient
from backend.app import create_app
from backend.shared.models import Audit
from backend.reservation.models import User
from backend.mobility.models import Hub, Vehicle
from backend.shared.rules import DomainError
from backend.shared.persistence import TABLES

from conftest import read, post, reserve


def test_read_transaction_is_consistent_read_only_and_cache_does_not_survive(campus, actors):
    app, _ = campus
    with app.state.campus.db.read() as tx:
        vehicle = tx.repo(Vehicle).get("EV-001")
        assert vehicle.status == "Available"
        vehicle.status = "Maintenance"
        assert tx.repo(Vehicle).get("EV-001").status == "Available"
        with pytest.raises(DomainError, match="chỉ đọc"):
            tx.repo(Vehicle).save(vehicle)
        actors["operator"].patch(
            "/api/v1/mobility/vehicles/EV-001/maintenance",
            json={"status": "Maintenance", "reason": "Read snapshot isolation test"},
        ).raise_for_status()
        assert tx.repo(Vehicle).get("EV-001").status == "Available"
    assert read(actors["student"], "/mobility/vehicles/EV-001")["status"] == "Maintenance"


def test_restart_persists_data_and_seed_does_not_overwrite(tmp_path):
    url = "sqlite:///" + (tmp_path / "restart.sqlite").as_posix()
    for iteration in range(2):
        app = create_app(url, worker_enabled=False)
        with TestClient(app) as client:
            post(
                client,
                "/auth/login",
                {"identifier": "student@campus.demo", "password": "Campus@123"},
            )
            if iteration == 0:
                booking_id = reserve(client)["reservation"]["id"]
            else:
                assert read(client, "/reservations/vehicles")[0]["id"] == booking_id
                with app.state.campus.db.read() as tx:
                    assert len(tx.repo(User).list()) == 9 and len(tx.repo(Hub).list()) == 12


def test_append_only_audit_enforced_in_database_and_reset_preserves_accounts(campus, actors):
    app, _ = campus
    original = read(actors["operator"], "/operations/audit-logs")
    with pytest.raises(DomainError):
        with app.state.campus.db.write() as tx:
            tx.connection.execute(TABLES[Audit].delete())
    reserve(actors["student"])
    post(actors["operator"], "/demo/reset")
    assert read(actors["student"], "/auth/me")["id"] == "STU-01"
    assert read(actors["student"], "/reservations/vehicles") == []
    after = read(actors["operator"], "/operations/audit-logs")
    assert {row["id"] for row in original}.issubset({row["id"] for row in after})
    assert any(row["action"] == "DEMO_RESET" for row in after)
