"""Tests for UC-P4-05 & UC-P4-06: Isolated What-if Simulation, Determinism & Decisions."""

from __future__ import annotations

from copy import deepcopy

import pytest

from backend.mobility import repository as p1_repo
from backend.operations.adapters import (
    P1MobilityAdapter,
    SeededP2ReservationAdapter,
    SeededP3ChargingAdapter,
    compute_canonical_hash,
)


@pytest.mark.parametrize(
    "scenario_type,params",
    [
        ("DEMAND_SURGE", {"demand_increase_pct": 40.0}),
        ("HUB_CAPACITY_STRESS", {"unavailable_parking_spaces": 2, "clustering_inflow_vehicles": 4}),
        ("CHARGING_DEMAND_SURGE", {"charging_demand_increase_pct": 60.0}),
        ("CHARGER_FAILURE", {"charger_failures": 2}),
        ("VEHICLE_CLUSTERING", {"clustering_inflow_vehicles": 5, "demand_increase_pct": 25.0}),
    ],
)
def test_tc_sim_01_03_all_five_scenario_templates_execute_and_produce_kpis(
    p4_client, scenario_type, params
):
    templates = p4_client.get("/api/v1/simulations/templates").json()
    assert len(templates) == 5

    res = p4_client.post(
        "/api/v1/simulations",
        json={
            "name": f"Test {scenario_type}",
            "scenario_type": scenario_type,
            "target_hub_ids": ["HUB_METRO"],
            "start_offset_minutes": 0,
            "duration_minutes": 60,
            "horizon_minutes": 120,
            "step_minutes": 5,
            "parameters": params,
        },
    )
    assert res.status_code == 202
    run = res.json()
    assert run["status"] == "COMPLETED"
    assert run["isolation_verified"] is True

    results = p4_client.get(f"/api/v1/simulations/{run['run_id']}/results")
    assert results.status_code == 200
    body = results.json()
    assert "baseline_kpis" in body
    assert "scenario_kpis" in body
    assert "deltas" in body
    assert len(body["hub_impacts"]) == 5
    assert len(body["recommendations"]) >= 1


def test_tc_sim_02_invalid_parameters_rejected_without_creating_run(p4_client):
    before_runs = p4_client.get("/api/v1/simulations").json()

    bad1 = p4_client.post(
        "/api/v1/simulations",
        json={
            "name": "Invalid negative surge",
            "scenario_type": "DEMAND_SURGE",
            "horizon_minutes": 120,
            "parameters": {"demand_increase_pct": -150.0},
        },
    )
    assert bad1.status_code == 422

    bad2 = p4_client.post(
        "/api/v1/simulations",
        json={
            "name": "Unknown hub target",
            "scenario_type": "DEMAND_SURGE",
            "target_hub_ids": ["HUB_DOES_NOT_EXIST"],
            "horizon_minutes": 120,
        },
    )
    assert bad2.status_code == 422

    after_runs = p4_client.get("/api/v1/simulations").json()
    assert len(after_runs) == len(before_runs)


def test_tc_sim_04_strict_operational_data_isolation(p4_client):
    """MANDATORY ISOLATION INVARIANT: S_operational_after == S_operational_before."""
    p1 = P1MobilityAdapter()
    p2 = SeededP2ReservationAdapter()
    p3 = SeededP3ChargingAdapter()

    pre_p1_mem = {
        "hubs": deepcopy({k: v.model_dump() for k, v in p1_repo.hubs.items()}),
        "vehicles": deepcopy({k: v.model_dump() for k, v in p1_repo.vehicles.items()}),
        "spaces": deepcopy({k: v.model_dump() for k, v in p1_repo.spaces.items()}),
    }
    pre_hash_p1 = compute_canonical_hash(p1.read_operational_state().data)
    pre_hash_p2 = compute_canonical_hash(p2.read_demand_signals(120).data)
    pre_hash_p3 = compute_canonical_hash(p3.read_charging_telemetry().data)

    # Execute aggressive compound stress simulation mutating hypothetical vehicles, bays, chargers & queues
    res = p4_client.post(
        "/api/v1/simulations",
        json={
            "name": "Extreme Compound Stress Isolation Proof",
            "scenario_type": "CUSTOM",
            "target_hub_ids": ["HUB_METRO", "HUB_LIBRARY", "HUB_DORM_A"],
            "start_offset_minutes": 0,
            "duration_minutes": 120,
            "horizon_minutes": 120,
            "step_minutes": 1,
            "parameters": {
                "demand_increase_pct": 200.0,
                "charging_demand_increase_pct": 150.0,
                "vehicle_failures": 4,
                "charger_failures": 3,
                "unavailable_parking_spaces": 3,
                "clustering_inflow_vehicles": 6,
            },
        },
    )
    assert res.status_code == 202
    run = res.json()
    assert run["status"] == "COMPLETED"
    assert run["isolation_verified"] is True
    assert run["pre_run_source_hash"] == run["post_run_source_hash"]

    post_p1_mem = {
        "hubs": {k: v.model_dump() for k, v in p1_repo.hubs.items()},
        "vehicles": {k: v.model_dump() for k, v in p1_repo.vehicles.items()},
        "spaces": {k: v.model_dump() for k, v in p1_repo.spaces.items()},
    }
    assert post_p1_mem == pre_p1_mem
    assert compute_canonical_hash(p1.read_operational_state().data) == pre_hash_p1
    assert compute_canonical_hash(p2.read_demand_signals(120).data) == pre_hash_p2
    assert compute_canonical_hash(p3.read_charging_telemetry().data) == pre_hash_p3


def test_tc_sim_05_06_10_determinism_failure_and_cancellation(p4_client):
    # First run captures a snapshot
    r1 = p4_client.post(
        "/api/v1/simulations",
        json={
            "name": "Deterministic Run A",
            "scenario_type": "DEMAND_SURGE",
            "target_hub_ids": ["HUB_METRO"],
            "horizon_minutes": 120,
            "step_minutes": 5,
            "parameters": {"demand_increase_pct": 40.0},
        },
    ).json()
    snap_id = r1["snapshot_id"]

    # Second run on same snapshot + parameters -> bit-for-bit identical KPIs (TC-SIM-05)
    r2 = p4_client.post(
        "/api/v1/simulations",
        json={
            "name": "Deterministic Run B",
            "scenario_type": "DEMAND_SURGE",
            "target_hub_ids": ["HUB_METRO"],
            "horizon_minutes": 120,
            "step_minutes": 5,
            "snapshot_id": snap_id,
            "parameters": {"demand_increase_pct": 40.0},
        },
    ).json()

    res1 = p4_client.get(f"/api/v1/simulations/{r1['run_id']}/results").json()
    res2 = p4_client.get(f"/api/v1/simulations/{r2['run_id']}/results").json()
    assert res1["baseline_kpis"] == res2["baseline_kpis"]
    assert res1["scenario_kpis"] == res2["scenario_kpis"]
    assert res1["deltas"] == res2["deltas"]
    assert [x["title"] for x in res1["recommendations"]] == [
        x["title"] for x in res2["recommendations"]
    ]

    # TC-SIM-06: Engine failure marks run FAILED, preserves operational isolation
    failed_run = p4_client.post(
        "/api/v1/simulations",
        json={
            "name": "Engine Fault Injection",
            "scenario_type": "DEMAND_SURGE",
            "horizon_minutes": 60,
            "step_minutes": 5,
            "parameters": {"demand_increase_pct": 30.0, "inject_engine_error": True},
        },
    ).json()
    assert failed_run["status"] == "FAILED"
    assert "Injected deterministic simulation engine fault" in failed_run["error_summary"]
    assert failed_run["isolation_verified"] is True
    assert p4_client.get(f"/api/v1/simulations/{failed_run['run_id']}/results").status_code == 409

    # TC-SIM-10: Queued run cancellation
    queued_run = p4_client.post(
        "/api/v1/simulations",
        json={
            "name": "Deferred Queued Run",
            "scenario_type": "CHARGER_FAILURE",
            "horizon_minutes": 60,
            "defer_execution": True,
            "parameters": {"charger_failures": 1},
        },
    ).json()
    assert queued_run["status"] == "QUEUED"

    cancelled = p4_client.post(
        f"/api/v1/simulations/{queued_run['run_id']}/cancel",
        json={"reason": "Operator adjusted target hub selection."},
    )
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "CANCELLED"
    assert cancelled.json()["isolation_verified"] is True


def test_tc_sim_07_08_09_decision_export_and_plan_draft_creation(p4_client):
    run = p4_client.post(
        "/api/v1/simulations",
        json={
            "name": "Metro Peak Demand Surge +40%",
            "scenario_type": "DEMAND_SURGE",
            "target_hub_ids": ["HUB_METRO"],
            "duration_minutes": 60,
            "horizon_minutes": 120,
            "step_minutes": 5,
            "parameters": {"demand_increase_pct": 40.0},
        },
    ).json()
    run_id = run["run_id"]
    results = p4_client.get(f"/api/v1/simulations/{run_id}/results").json()

    redist_rec = next(
        r for r in results["recommendations"] if r["recommendation_type"] == "REDISTRIBUTION"
    )

    # TC-SIM-09: Save operational decision & check audit
    decision = p4_client.post(
        f"/api/v1/simulations/{run_id}/decisions",
        json={
            "decision_type": "ADOPT_MITIGATION",
            "decision_note": "Pre-position surplus vehicles ahead of 17:00 Metro arrival wave.",
            "selected_recommendation_id": redist_rec["recommendation_id"],
        },
    )
    assert decision.status_code == 201

    # Export CSV & Markdown reports
    csv_exp = p4_client.get(f"/api/v1/simulations/{run_id}/export", params={"format": "csv"})
    md_exp = p4_client.get(f"/api/v1/simulations/{run_id}/export", params={"format": "markdown"})
    assert csv_exp.status_code == 200 and "NETWORK_KPI" in csv_exp.text
    assert md_exp.status_code == 200 and "# What-if Simulation Report" in md_exp.text

    # TC-SIM-08: Create DRAFT RedistributionPlan from recommendation (never auto-approved!)
    draft_plan = p4_client.post(
        f"/api/v1/simulations/{run_id}/recommendations/{redist_rec['recommendation_id']}/create-plan-draft",
        json={"reason": "Prepare draft transfer plan from What-if surge analysis."},
    )
    assert draft_plan.status_code == 201
    plan_body = draft_plan.json()
    assert plan_body["status"] == "DRAFT"
    assert plan_body["source_run_id"] == run_id
    assert plan_body["source_recommendation_id"] == redist_rec["recommendation_id"]
    assert plan_body["snapshot_id"] != run["snapshot_id"]  # Fresh live snapshot captured!

