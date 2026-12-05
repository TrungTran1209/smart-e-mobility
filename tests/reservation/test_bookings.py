from conftest import read, post, at, reserve


def test_non_overlapping_intervals_share_a_vehicle_and_overlap_rolls_back(actors):
    first, second, third = actors["student"], actors["student2"], actors["student3"]
    t30, t60, t90 = at(first, 30), at(first, 60), at(first, 90)
    a = reserve(first, start_time=t30, end_time=t60)["reservation"]
    b = reserve(second, start_time=t60, end_time=t90)["reservation"]
    response = third.post(
        "/api/v1/reservations/vehicles",
        json={"vehicle_id": "EV-001", "start_time": at(third, 45), "end_time": at(third, 75)},
    )
    assert response.status_code == 409
    assert read(third, "/reservations/vehicles") == []
    post(first, f"/reservations/vehicles/{a['id']}/cancel")
    assert read(first, "/mobility/vehicles/EV-001")["status"] == "Reserved"
    post(second, f"/reservations/vehicles/{b['id']}/cancel")
    assert read(first, "/mobility/vehicles/EV-001")["status"] == "Available"


def test_two_independent_connections_yield_one_winner(actors):
    result = post(actors["operator"], "/demo/concurrency-race", {"vehicle_id": "EV-001"})
    assert result["invariant_passed"]
    assert sorted(a["status_code"] for a in result["attempts"]) == [200, 409]
    assert result["final_vehicle"]["version"] == result["initial_version"] + 1
    assert sum(len(read(actors[s], "/reservations/vehicles")) for s in ("student", "student2")) == 1


def test_no_show_expires_and_security_clock_is_separate(actors):
    client, operator = actors["student"], actors["operator"]
    booking = reserve(client)["reservation"]
    post(operator, "/demo/clock/advance", {"minutes": 15})
    assert read(client, f"/reservations/vehicles/{booking['id']}")["status"] == "EXPIRED"
    assert read(client, "/mobility/vehicles/EV-001")["status"] == "Available"
    assert client.post(f"/api/v1/reservations/vehicles/{booking['id']}/pickup").status_code == 409
    post(operator, "/demo/clock/advance", {"minutes": 1440})
    assert read(client, "/auth/me")["id"] == "STU-01"
