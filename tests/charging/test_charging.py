from backend.reservation.models import ParkingBooking
from backend.charging.models import ChargeRequest
from conftest import read, post, patch, at, reserve


def test_failed_paired_schedule_rolls_back_parking_and_audit(campus, actors):
    app, _ = campus
    client = actors["student"]
    before = read(client, "/mobility/hubs/HUB_LIBRARY/capacity")
    response = client.post(
        "/api/v1/charging/scheduled-requests",
        json={
            "private_vehicle_id": "PEV-001",
            "hub_id": "HUB_LIBRARY",
            "end_time": at(client, 60),
            "expected_battery_percent": 40,
        },
    )
    assert response.status_code == 409
    assert read(client, "/reservations/parking") == []
    assert read(client, "/mobility/hubs/HUB_LIBRARY/capacity") == before
    with app.state.campus.db.read() as tx:
        assert tx.repo(ParkingBooking).list() == []
        assert not tx.repo(ChargeRequest).list(vehicle_id="PEV-001")
    assert not any(
        row["action"] == "PARKING_RESERVED"
        for row in read(actors["operator"], "/operations/audit-logs")
    )


def test_private_full_charge_keeps_occupancy_until_checkout(actors):
    student, operator = actors["student"], actors["operator"]
    schedule = post(
        student,
        "/charging/scheduled-requests",
        {
            "private_vehicle_id": "PEV-001",
            "hub_id": "HUB_METRO",
            "end_time": at(student, 60),
            "expected_battery_percent": 99,
        },
        expected=201,
    )
    request_id, parking_id = schedule["request"]["id"], schedule["parking_reservation"]["id"]
    active = post(student, f"/charging/requests/{request_id}/check-in", {"battery_percent": 99})
    space_id = active["parking_reservation"]["parking_space_id"]
    post(operator, "/demo/clock/advance", {"minutes": 1})
    assert read(student, f"/charging/requests/{request_id}")["request"]["status"] == "COMPLETED"
    assert read(student, f"/reservations/parking/{parking_id}")["status"] == "CHECKED_IN"
    spaces = read(student, "/mobility/hubs/HUB_METRO/parking-spaces")
    assert next(s for s in spaces if s["id"] == space_id)["vehicle_id"] == "PEV-001"
    post(student, f"/reservations/parking/{parking_id}/check-out")
    assert (
        next(
            s
            for s in read(student, "/mobility/hubs/HUB_METRO/parking-spaces")
            if s["id"] == space_id
        )["status"]
        == "Available"
    )


def test_paired_no_show_releases_both_resources(actors):
    student, operator = actors["student"], actors["operator"]
    schedule = post(
        student,
        "/charging/scheduled-requests",
        {
            "private_vehicle_id": "PEV-001",
            "hub_id": "HUB_METRO",
            "end_time": at(student, 60),
            "expected_battery_percent": 40,
        },
        expected=201,
    )
    advance = post(operator, "/demo/clock/advance", {"minutes": 15})
    assert advance["summary"]["expired_parking_reservations"] == 1
    assert advance["summary"]["cancelled_charging_schedules"] == 1
    request = read(student, f"/charging/requests/{schedule['request']['id']}")
    assert (
        request["request"]["status"] == "CANCELLED"
        and request["parking_reservation"]["status"] == "EXPIRED"
    )
    assert request["request"]["charging_point_id"] is None


def test_fault_preserves_soc_request_identity_and_fails_over(actors):
    operator = actors["operator"]
    original = next(r for r in read(operator, "/charging/requests") if r["vehicle_id"] == "EV-002")
    post(operator, "/demo/clock/advance", {"minutes": 5})
    before = read(operator, f"/charging/requests/{original['id']}")
    patch(operator, "/charging/points/CP-MET-01/status", {"status": "Faulty"})
    after = read(operator, f"/charging/requests/{original['id']}")
    assert after["request"]["id"] == original["id"] and after["request"]["status"] == "ACTIVE"
    assert after["request"]["charging_point_id"] == "CP-MET-02"
    assert (
        after["session"]["initial_battery_percent"] >= before["session"]["current_battery_percent"]
    )
    assert (
        read(operator, f"/charging/sessions/{before['session']['id']}")["status"] == "INTERRUPTED"
    )
    assert any(i["type"] == "CHARGER_FAILURE" for i in read(operator, "/operations/incidents"))


def test_interrupted_private_schedule_ends_without_charging_past_its_window(actors):
    student, operator = actors["student"], actors["operator"]
    schedule = post(
        student,
        "/charging/scheduled-requests",
        {
            "private_vehicle_id": "PEV-001",
            "hub_id": "HUB_DORM_A",
            "end_time": at(student, 5),
            "expected_battery_percent": 20,
        },
        expected=201,
    )
    request_id = schedule["request"]["id"]
    post(student, f"/charging/requests/{request_id}/check-in", {"battery_percent": 20})
    patch(operator, "/charging/points/CP-DORM-01/status", {"status": "Faulty"})
    interrupted = read(student, f"/charging/requests/{request_id}")
    assert interrupted["request"]["status"] == "QUEUED"
    pin = interrupted["request"]["current_battery_percent"]
    post(operator, "/demo/clock/advance", {"minutes": 6})
    ended = read(student, f"/charging/requests/{request_id}")
    assert (
        ended["request"]["status"] == "COMPLETED"
        and ended["request"]["message"] == "SCHEDULE_ENDED"
    )
    assert ended["request"]["current_battery_percent"] == pin
    assert ended["parking_reservation"]["status"] == "CHECKED_IN"
    patch(operator, "/charging/points/CP-DORM-01/status", {"status": "Available"})
    assert read(student, f"/charging/requests/{request_id}")["session"]["status"] == "INTERRUPTED"


def test_queued_fleet_vehicle_can_be_reserved_and_queue_is_cancelled(actors):
    operator, student = actors["operator"], actors["student"]
    post(
        operator,
        "/charging/requests",
        {"vehicle_type": "SHARED", "vehicle_id": "EV-005", "hub_id": "HUB_DORM_A"},
        expected=201,
    )
    queued = post(
        operator,
        "/charging/requests",
        {"vehicle_type": "SHARED", "vehicle_id": "EV-006", "hub_id": "HUB_DORM_A"},
        expected=201,
    )
    assert queued["request"]["status"] == "QUEUED"
    reserve(student, "EV-006")
    assert (
        read(operator, f"/charging/requests/{queued['request']['id']}")["request"]["status"]
        == "CANCELLED"
    )
