def test_operator_can_put_available_vehicle_into_maintenance(client):
    response = client.patch(
        "/api/v1/mobility/vehicles/EV-001/status",
        json={"status": "Maintenance", "note": "Brake inspection"},
    )

    assert response.status_code == 200
    assert response.json()["vehicle"]["status"] == "Maintenance"
    assert response.json()["note"] == "Brake inspection"


def test_operator_can_restore_vehicle_and_receive_low_battery_warning(client):
    from backend.mobility import main as mobility_api

    mobility_api.vehicles["EV-007"].battery_percent = 25
    response = client.patch(
        "/api/v1/mobility/vehicles/EV-007/status",
        json={"status": "Available", "note": "Repair complete"},
    )

    assert response.status_code == 200
    assert response.json()["vehicle"]["status"] == "Available"
    assert response.json()["warning"] == "Low battery; vehicle is not rentable"


def test_operator_cannot_maintain_reserved_or_in_use_vehicle(client):
    for vehicle_id in ("EV-003", "EV-004"):
        response = client.patch(
            f"/api/v1/mobility/vehicles/{vehicle_id}/status",
            json={"status": "Maintenance", "note": "Fault"},
        )
        assert response.status_code == 409

    vehicles = client.get("/api/v1/mobility/hubs/HUB_METRO/vehicles").json()
    assert next(v for v in vehicles if v["id"] == "EV-003")["status"] == "Reserved"
    assert next(v for v in vehicles if v["id"] == "EV-004")["status"] == "In Use"


def test_vehicle_status_update_rejects_invalid_status_and_missing_note(client):
    invalid_status = client.patch(
        "/api/v1/mobility/vehicles/EV-001/status",
        json={"status": "Broken", "note": "Fault"},
    )
    missing_note = client.patch(
        "/api/v1/mobility/vehicles/EV-001/status",
        json={"status": "Maintenance", "note": ""},
    )

    assert invalid_status.status_code == 422
    assert missing_note.status_code == 422


def test_operator_can_mark_empty_space_unavailable_and_restore_it(client):
    unavailable = client.patch(
        "/api/v1/mobility/parking-spaces/HUB_METRO-P09/status",
        json={"status": "Unavailable", "note": "Surface repair"},
    )
    restored = client.patch(
        "/api/v1/mobility/parking-spaces/HUB_METRO-P09/status",
        json={"status": "Available", "note": "Repair complete"},
    )

    assert unavailable.status_code == 200
    assert unavailable.json()["capacity"]["usable_capacity"] == 8
    assert restored.status_code == 200
    assert restored.json()["capacity"]["usable_capacity"] == 9
    assert restored.json()["space"]["status"] == "Available"


def test_operator_cannot_mark_occupied_or_reserved_space_unavailable(client):
    occupied = client.patch(
        "/api/v1/mobility/parking-spaces/HUB_METRO-P01/status",
        json={"status": "Unavailable", "note": "Inspect"},
    )
    reserved = client.patch(
        "/api/v1/mobility/parking-spaces/HUB_METRO-P07/status",
        json={"status": "Unavailable", "note": "Inspect"},
    )

    assert occupied.status_code == 409
    assert reserved.status_code == 409


def test_space_status_update_rejects_unknown_space_and_invalid_status(client):
    unknown = client.patch(
        "/api/v1/mobility/parking-spaces/UNKNOWN/status",
        json={"status": "Unavailable", "note": "Inspect"},
    )
    invalid = client.patch(
        "/api/v1/mobility/parking-spaces/HUB_METRO-P09/status",
        json={"status": "Occupied", "note": "Manual change"},
    )

    assert unknown.status_code == 404
    assert invalid.status_code == 409
