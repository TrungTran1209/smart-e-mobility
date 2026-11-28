import pytest

from backend.shared.rules import data
from backend.simulation.engine import Workspace
from conftest import read, post, reserve, at


@pytest.mark.parametrize(
    "scenario,target,parameters",
    [
        ("DEMAND_SURGE", "HUB_METRO", {"demand_increase_percent": 120}),
        ("HUB_CAPACITY_STRESS", "HUB_LIBRARY", {"closed_parking_spaces": 1}),
        ("CHARGING_DEMAND_SURGE", "HUB_METRO", {"charging_demand_increase_percent": 100}),
        ("CHARGER_FAILURE", "HUB_METRO", {"failed_charging_points": 1}),
        (
            "VEHICLE_CLUSTERING",
            "HUB_LIBRARY",
            {"source_hub_id": "HUB_CAMPUS_EAST", "clustering_vehicle_count": 2},
        ),
    ],
)
def test_all_five_scenarios_are_isolated_and_preserve_source(
    campus, actors, scenario, target, parameters
):
    app, _ = campus
    operator = actors["operator"]
    result = post(
        operator,
        "/simulations",
        {
            "scenario_type": scenario,
            "target_hub_id": target,
            "horizon_minutes": 120,
            "step_minutes": 10,
            "parameters": parameters,
        },
        expected=201,
    )
    assert result["status"] == "COMPLETED", result
    assert result["isolation_verified"] and result["source_hashes_match"]
    kpis = read(operator, f"/simulations/{result['id']}/results")
    assert len(kpis["timeline"]) == 13 and kpis["baseline"]["served_demand"] >= 0
    assert read(operator, "/operations/network/overview")["totals"]["shared_vehicles"] == 12


def test_fair_ab_and_idempotent_drafts_do_not_hold_live_vehicle(actors):
    operator, student = actors["operator"], actors["student"]
    body = {
        "scenario_type": "DEMAND_SURGE",
        "target_hub_id": "HUB_METRO",
        "horizon_minutes": 120,
        "step_minutes": 10,
        "parameters": {"demand_increase_percent": 120},
    }
    a = post(operator, "/simulations", body, expected=201)
    interventions = [
        {
            "source_hub_id": "HUB_CAMPUS_EAST",
            "target_hub_id": "HUB_METRO",
            "quantity": 1,
            "apply_at_minute": 0,
        }
    ]
    b = post(
        operator,
        "/simulations",
        {
            **body,
            "snapshot_id": a["snapshot_id"],
            "parameters": {**body["parameters"], "pre_transfers": interventions},
        },
        expected=201,
    )
    assert b["status"] == "COMPLETED", b
    comparison = read(operator, f"/simulations/compare?run_a={a['id']}&run_b={b['id']}")
    assert comparison["fair_comparison"] and comparison["same_snapshot"]
    outcome = read(operator, f"/simulations/{b['id']}/results")["pre_transfer_outcomes"]
    assert outcome[0]["status"] == "APPLIED", outcome
    first = post(operator, f"/simulations/{b['id']}/create-plan-drafts", expected=201)
    second = post(operator, f"/simulations/{b['id']}/create-plan-drafts")
    plan = first["plans"][0]
    assert (
        second["plans"][0]["id"] == plan["id"] and plan["status"] == "DRAFT" and not plan["items"]
    )
    reserve(student, plan["vehicle_ids"][0])
    response = actors["supervisor"].post(
        f"/api/v1/operations/redistribution-plans/{plan['id']}/actions", json={"action": "approve"}
    )
    assert response.status_code == 409
    assert read(operator, f"/operations/redistribution-plans/{plan['id']}")["status"] == "DRAFT"


def test_failed_engine_does_not_write_live_state(campus, actors):
    app, _ = campus

    def fail(*_):
        raise RuntimeError("Intentional test failure")

    app.state.campus.simulation.engine = fail
    result = post(
        actors["operator"],
        "/simulations",
        {
            "scenario_type": "DEMAND_SURGE",
            "target_hub_id": "HUB_METRO",
            "horizon_minutes": 60,
            "step_minutes": 5,
        },
        expected=201,
    )
    assert (
        result["status"] == "FAILED"
        and result["isolation_verified"]
        and result["source_hashes_match"]
    )
    assert actors["operator"].get(f"/api/v1/simulations/{result['id']}/results").status_code == 409


def test_comparison_warns_when_snapshots_differ(actors):
    client = actors["operator"]
    body = {
        "scenario_type": "DEMAND_SURGE",
        "target_hub_id": "HUB_METRO",
        "horizon_minutes": 30,
        "step_minutes": 5,
    }
    a = post(client, "/simulations", body, expected=201)
    b = post(client, "/simulations", body, expected=201)
    result = read(client, f"/simulations/compare?run_a={a['id']}&run_b={b['id']}")
    assert not result["fair_comparison"] and not result["same_snapshot"] and result["warnings"]


def test_live_and_snapshot_redirect_adapters_agree_with_a_future_vehicle_booking(campus, actors):
    app, _ = campus
    client = actors["student"]
    reserve(client, start_time=at(client, 10), end_time=at(client, 70))
    ctx = app.state.campus

    def capture(tx):
        snapshot = ctx.simulation.capture(tx, 30)
        return data(snapshot), ctx.mobility.redirect_state(tx)

    snapshot, live = ctx.command(capture)
    assert Workspace(snapshot, {}).redirect_state() == live


def test_snapshot_with_rental_charging_reuses_its_bay_and_returns_only_once(campus, actors):
    app, _ = campus
    student, operator = actors["student"], actors["operator"]
    booking = reserve(student)["reservation"]
    rental = post(student, f"/reservations/vehicles/{booking['id']}/pickup")["rental"]
    charging = post(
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
    ctx = app.state.campus
    snapshot = ctx.command(lambda tx: data(ctx.simulation.capture(tx, 30)))
    ws = Workspace(snapshot, {})
    original_bay = ws.find("vehicles", "EV-001")["parking_space_id"]
    ws.step(18)
    ws.verify()
    assert ws.find("rentals", rental["id"])["status"] == "COMPLETED"
    assert ws.find("vehicles", "EV-001")["parking_space_id"] == original_bay
    assert ws.find("requests", charging["request"]["id"])["context"] == "FLEET"
    assert sum(t["vehicle_id"] == "EV-001" for t in ws.trips) == 0
    assert (
        sum(s["vehicle_id"] == "EV-001" and s["status"] == "ACTIVE" for s in ws.rows("sessions"))
        == 1
    )
    run = post(
        operator,
        "/simulations",
        {
            "snapshot_id": snapshot["id"],
            "scenario_type": "DEMAND_SURGE",
            "target_hub_id": "HUB_METRO",
            "horizon_minutes": 30,
            "step_minutes": 5,
        },
        expected=201,
    )
    assert (
        run["status"] == "COMPLETED" and run["isolation_verified"] and run["source_hashes_match"]
    ), run
    assert read(student, f"/rental-sessions/{rental['id']}")["rental"]["status"] == "ACTIVE"
