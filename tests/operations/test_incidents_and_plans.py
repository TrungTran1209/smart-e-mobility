import pytest
from backend.mobility.models import Space


from conftest import read, post, patch, reserve, at


def test_incident_dedup_escalation_lifecycle_does_not_repair_charger(actors):
    client = actors["operator"]
    payload = {
        "type": "CHARGER_FAILURE",
        "severity": "HIGH",
        "title": "Cổng lỗi",
        "description": "Cần kiểm tra",
        "hub_id": "HUB_LIBRARY",
        "resource_type": "Point",
        "resource_id": "CP-LIB-01",
    }
    incident = post(client, "/operations/incidents", payload, expected=201)
    again = post(client, "/operations/incidents", payload)
    assert incident["id"] == again["id"] and again["occurrence_count"] == 2
    post(client, "/demo/clock/advance", {"minutes": 30})
    assert read(client, f"/operations/incidents/{incident['id']}")["severity"] == "CRITICAL"
    for action in ("acknowledge", "start_investigation", "resolve", "close"):
        post(
            client,
            f"/operations/incidents/{incident['id']}/actions",
            {
                "action": action,
                "resolution_summary": "Đã kiểm tra" if action == "resolve" else None,
            },
        )
    assert read(client, f"/operations/incidents/{incident['id']}")["status"] == "CLOSED"
    assert read(client, "/charging/hubs/HUB_LIBRARY/points")[0]["status"] == "Faulty"


def test_approved_plan_holds_resources_and_arrival_preserves_vehicle_count(actors):
    operator, supervisor, student = actors["operator"], actors["supervisor"], actors["student"]
    plan = post(
        operator,
        "/operations/redistribution-plans",
        {
            "source_hub_id": "HUB_CAMPUS_EAST",
            "target_hub_id": "HUB_LIBRARY",
            "vehicle_ids": ["EV-009"],
        },
        expected=201,
    )
    assert (
        operator.post(
            f"/api/v1/operations/redistribution-plans/{plan['id']}/actions",
            json={"action": "approve"},
        ).status_code
        == 403
    )
    plan = post(
        supervisor, f"/operations/redistribution-plans/{plan['id']}/actions", {"action": "approve"}
    )
    assert student.post(
        "/api/v1/reservations/vehicles",
        json={"vehicle_id": "EV-009", "end_time": plan["created_at"]},
    ).status_code in {409, 422}
    assert not read(student, "/mobility/vehicles/EV-009")["rentable"]
    post(operator, f"/operations/redistribution-plans/{plan['id']}/actions", {"action": "dispatch"})
    overview = read(operator, "/operations/network/overview")
    assert (
        overview["totals"]["shared_vehicles"] == 28
        and sum(h["vehicles"]["total"] for h in overview["hubs"]) == 27
    )
    final = patch(
        operator,
        f"/operations/redistribution-plans/{plan['id']}/items/{plan['items'][0]['id']}",
        {"status": "ARRIVED"},
    )
    assert final["status"] == "COMPLETED"
    vehicle = read(student, "/mobility/vehicles/EV-009")
    assert (
        vehicle["hub_id"] == "HUB_LIBRARY"
        and vehicle["parking_space_id"] == plan["items"][0]["target_parking_space_id"]
    )
    assert read(operator, "/operations/network/overview")["totals"]["shared_vehicles"] == 28


def test_redistribution_cannot_move_a_vehicle_with_a_future_pickup_commitment(actors):
    student, operator = actors["student"], actors["operator"]
    reserve(student, "EV-009", start_time=at(student, 90), end_time=at(student, 150))
    response = operator.post(
        "/api/v1/operations/redistribution-plans",
        json={
            "source_hub_id": "HUB_CAMPUS_EAST",
            "target_hub_id": "HUB_LIBRARY",
            "vehicle_ids": ["EV-009"],
        },
    )
    assert response.status_code == 409
    assert read(operator, "/operations/redistribution-plans") == []
    assert read(student, "/mobility/vehicles/EV-009")["hub_id"] == "HUB_CAMPUS_EAST"


def test_failed_arrival_does_not_mark_item_arrived(campus, actors):
    app, _ = campus
    operator, supervisor = actors["operator"], actors["supervisor"]
    plan = post(
        operator,
        "/operations/redistribution-plans",
        {
            "source_hub_id": "HUB_CAMPUS_EAST",
            "target_hub_id": "HUB_LIBRARY",
            "vehicle_ids": ["EV-009"],
        },
        expected=201,
    )
    plan = post(
        supervisor, f"/operations/redistribution-plans/{plan['id']}/actions", {"action": "approve"}
    )
    post(operator, f"/operations/redistribution-plans/{plan['id']}/actions", {"action": "dispatch"})
    item = plan["items"][0]
    with app.state.campus.db.write() as tx:
        space = tx.repo(Space).get(item["target_parking_space_id"])
        space.vehicle_kind, space.vehicle_id, space.status = "PRIVATE", "PEV-001", "Occupied"
        tx.repo(Space).save(space)
    response = operator.patch(
        f"/api/v1/operations/redistribution-plans/{plan['id']}/items/{item['id']}",
        json={"status": "ARRIVED"},
    )
    assert response.status_code == 409
    assert (
        read(operator, f"/operations/redistribution-plans/{plan['id']}")["items"][0]["status"]
        == "DISPATCHED"
    )
    assert read(operator, "/mobility/vehicles/EV-009")["hub_id"] is None
