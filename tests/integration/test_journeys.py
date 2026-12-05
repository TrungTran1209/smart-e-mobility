from conftest import read, post, reserve


def test_booking_pickup_return_low_battery_and_exact_charge_completion(actors):
    student, operator = actors["student"], actors["operator"]
    booking = reserve(student)["reservation"]
    picked = post(student, f"/reservations/vehicles/{booking['id']}/pickup")
    assert picked["vehicle"]["hub_id"] is None and picked["vehicle"]["status"] == "In Use"
    returned = post(
        student,
        f"/rental-sessions/{picked['rental']['id']}/return",
        {"hub_id": "HUB_METRO", "battery_percent": 25},
    )
    assert returned["rental"]["status"] == "COMPLETED" and returned["charging_request"]
    request_id = returned["charging_request"]["id"]
    assert read(operator, f"/charging/requests/{request_id}")["request"]["status"] == "ACTIVE"
    result = post(operator, "/demo/clock/advance", {"minutes": 80})
    request = read(operator, f"/charging/requests/{request_id}")
    assert (
        request["request"]["status"] == "COMPLETED"
        and request["session"]["current_battery_percent"] == 100
    )
    assert read(student, "/mobility/vehicles/EV-001")["status"] == "Available"
    assert result["summary"]["completed_sessions"] >= 1


def test_rental_charging_does_not_end_trip_and_return_converts_same_request(actors):
    student, operator = actors["student"], actors["operator"]
    booking = reserve(student)["reservation"]
    rental = post(student, f"/reservations/vehicles/{booking['id']}/pickup")["rental"]
    charge = post(
        student,
        "/charging/requests",
        {
            "vehicle_type": "SHARED",
            "vehicle_id": "EV-001",
            "hub_id": "HUB_METRO",
            "rental_session_id": rental["id"],
            "battery_percent": 40,
        },
        expected=201,
    )
    assert charge["session"]["initial_battery_percent"] == 40
    assert read(student, f"/rental-sessions/{rental['id']}")["rental"]["status"] == "ACTIVE"
    assert read(student, "/mobility/vehicles/EV-001")["status"] == "In Use"
    result = post(student, f"/rental-sessions/{rental['id']}/return", {"hub_id": "HUB_METRO"})
    assert result["charging_request"]["id"] == charge["request"]["id"]
    assert result["charging_request"]["context"] == "FLEET"
    after = read(operator, f"/charging/requests/{charge['request']['id']}")
    assert (
        after["session"]["id"] == charge["session"]["id"] and after["session"]["status"] == "ACTIVE"
    )
    assert read(student, "/mobility/vehicles/EV-001")["status"] == "Charging"
