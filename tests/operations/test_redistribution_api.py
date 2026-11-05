"""Tests for UC-P4-03 & UC-P4-04: Vehicle Redistribution Recommendation, Approval & Tracking."""

from __future__ import annotations

from backend.mobility import repository as p1_repo
from backend.mobility.models import VehicleStatus
from backend.operations import router as ops_router
from backend.operations.adapters import P1MobilityAdapter
from backend.operations.redistribution_service import RedistributionService


def test_tc_ops_10_11_12_imbalance_formula_vehicle_filtering_and_constraints(p4_client):
    res = p4_client.post(
        "/api/v1/operations/redistribution/recommendations",
        json={"horizon_minutes": 60},
    )
    assert res.status_code == 200
    body = res.json()

    gaps = {g["hub_id"]: g for g in body["hub_imbalance_report"]}
    # HUB_CAMPUS_EAST: 6 eligible (EV-201..206; EV-207 is Maintenance), forecast=1, reserve=1 -> target=2, surplus=4
    assert gaps["HUB_CAMPUS_EAST"]["available_vehicles"] == 6
    assert gaps["HUB_CAMPUS_EAST"]["target_fleet"] == 2
    assert gaps["HUB_CAMPUS_EAST"]["surplus"] == 4
    assert gaps["HUB_CAMPUS_EAST"]["excluded_vehicle_counts"]["not_available"] == 1

    # HUB_DORM_A: EV-106 has 21% battery (excluded_low_battery=1), EV-107 is Charging (not_available=1)
    assert gaps["HUB_DORM_A"]["available_vehicles"] == 5
    assert gaps["HUB_DORM_A"]["excluded_vehicle_counts"]["low_battery"] == 1
    assert gaps["HUB_DORM_A"]["excluded_vehicle_counts"]["not_available"] == 1

    # HUB_METRO: 1 eligible (EV-001; EV-002 is 24% low battery, EV-003 Reserved, EV-004 In Use)
    # forecast=5, reserve=1 -> target=6, shortage=5, but destination_capacity=1!
    assert gaps["HUB_METRO"]["shortage"] == 5
    assert gaps["HUB_METRO"]["destination_capacity"] == 1

    # HUB_SERVICE is Inactive -> excluded (BR-OPS-03)
    assert gaps["HUB_SERVICE"]["active"] is False
    assert gaps["HUB_SERVICE"]["surplus"] == 0
    assert gaps["HUB_SERVICE"]["shortage"] == 0

    recs = body["recommendations"]
    assert len(recs) >= 2
    # Check HUB_METRO transfer is strictly capped by destination_capacity = 1 (TC-OPS-10)
    metro_rec = next(r for r in recs if r["target_hub_id"] == "HUB_METRO")
    assert metro_rec["recommended_quantity"] == 1
    # Check low-battery and non-available vehicles are never proposed (TC-OPS-11)
    all_selected_ids = {
        v["id"] for r in recs for v in r["eligible_vehicles"]
    }
    assert "EV-002" not in all_selected_ids
    assert "EV-106" not in all_selected_ids
    assert "EV-207" not in all_selected_ids
    # Source reserve protected (TC-OPS-12)
    assert all(
        all(c["passed"] for c in r["constraint_checks"]) for r in recs
    )


def test_tc_ops_13_14_approval_permission_and_stale_snapshot_guard(p4_client, monkeypatch):
    # Create & submit a plan from HUB_CAMPUS_EAST -> HUB_LIBRARY (2 vehicles)
    plan = p4_client.post(
        "/api/v1/operations/redistribution-plans",
        headers={"X-Actor-Role": "OPERATOR", "X-Actor-Id": "OP-01"},
        json={
            "name": "East to Library Morning Balance",
            "source_hub_id": "HUB_CAMPUS_EAST",
            "target_hub_id": "HUB_LIBRARY",
            "quantity": 2,
            "submit_immediately": True,
        },
    ).json()
    assert plan["status"] == "PROPOSED"
    plan_id = plan["plan_id"]

    # TC-OPS-14: Regular OPERATOR lacks redistribution:approve -> 403 Forbidden
    denied = p4_client.patch(
        f"/api/v1/operations/redistribution-plans/{plan_id}/status",
        headers={"X-Actor-Role": "OPERATOR", "X-Actor-Id": "OP-01"},
        json={"action": "approve", "reason": "Trying to self-approve"},
    )
    assert denied.status_code == 403

    # TC-OPS-13: Stale live P1 source blocks approval with 409
    stale_svc = RedistributionService(
        p1_adapter=P1MobilityAdapter(freshness_threshold_seconds=60, simulated_age_seconds=500)
    )
    monkeypatch.setattr(ops_router, "redistribution_service", stale_svc)
    stale_resp = p4_client.patch(
        f"/api/v1/operations/redistribution-plans/{plan_id}/status",
        headers={"X-Actor-Role": "SUPERVISOR", "X-Actor-Id": "SUP-01"},
        json={"action": "approve", "reason": "Approve on stale data"},
    )
    assert stale_resp.status_code == 409

    # Restore fresh service -> SUPERVISOR approval succeeds
    monkeypatch.setattr(ops_router, "redistribution_service", RedistributionService())
    approved = p4_client.patch(
        f"/api/v1/operations/redistribution-plans/{plan_id}/status",
        headers={"X-Actor-Role": "SUPERVISOR", "X-Actor-Id": "SUP-01"},
        json={"action": "approve", "reason": "Verified surplus & library shortage."},
    )
    assert approved.status_code == 200
    assert approved.json()["status"] == "APPROVED"


def test_tc_ops_15_16_dispatch_tracking_pending_sync_conflict_and_completion(p4_client):
    # Create, submit, approve, and dispatch a 2-vehicle plan
    plan = p4_client.post(
        "/api/v1/operations/redistribution-plans",
        json={
            "name": "East -> Library Dispatch Test",
            "source_hub_id": "HUB_CAMPUS_EAST",
            "target_hub_id": "HUB_LIBRARY",
            "quantity": 2,
            "submit_immediately": True,
        },
    ).json()
    plan_id = plan["plan_id"]

    p4_client.patch(
        f"/api/v1/operations/redistribution-plans/{plan_id}/status",
        headers={"X-Actor-Role": "SUPERVISOR"},
        json={"action": "approve", "reason": "Approved for dispatch"},
    )
    dispatched = p4_client.patch(
        f"/api/v1/operations/redistribution-plans/{plan_id}/status",
        json={"action": "dispatch", "dispatch_lead": "Crew Alpha"},
    ).json()
    assert dispatched["status"] == "IN_PROGRESS"
    item1, item2 = dispatched["items"][0], dispatched["items"][1]

    # TC-OPS-15: Item 1 arrives, Item 2 is BLOCKED -> Plan stays IN_PROGRESS
    p4_client.patch(
        f"/api/v1/operations/redistribution-plans/{plan_id}/items/{item1['item_id']}",
        json={"status": "ARRIVED", "note": "Docked at Library"},
    )
    blocked_state = p4_client.patch(
        f"/api/v1/operations/redistribution-plans/{plan_id}/items/{item2['item_id']}",
        json={"status": "BLOCKED", "exception_reason": "Flat tire during loading"},
    ).json()
    assert blocked_state["status"] == "IN_PROGRESS"

    # Unblock Item 2 -> ARRIVED, while P1 still has both vehicles at HUB_CAMPUS_EAST:
    # Must record sync_status = PENDING and MUST NOT falsely mark plan COMPLETED!
    arrived_pending = p4_client.patch(
        f"/api/v1/operations/redistribution-plans/{plan_id}/items/{item2['item_id']}",
        json={"status": "ARRIVED", "note": "Replacement van delivered vehicle"},
    ).json()
    assert arrived_pending["status"] == "IN_PROGRESS"
    assert arrived_pending["sync_status"] == "PENDING"
    assert all(i["p1_sync_status"] == "PENDING" for i in arrived_pending["items"])

    premature_complete = p4_client.patch(
        f"/api/v1/operations/redistribution-plans/{plan_id}/status",
        json={"action": "complete"},
    )
    assert premature_complete.status_code == 409

    # UC-P4-04 8b: Simulate P1 sync conflict (vehicle2 becomes Reserved concurrently in P1)
    v1_id, v2_id = item1["vehicle_id"], item2["vehicle_id"]
    p1_repo.vehicles[v2_id].status = VehicleStatus.RESERVED
    conflict_res = p4_client.patch(
        f"/api/v1/operations/redistribution-plans/{plan_id}/items/{item2['item_id']}",
        json={"status": "ARRIVED", "note": "Re-checking P1 sync"},
    ).json()
    assert conflict_res["sync_status"] == "CONFLICT"
    assert conflict_res["status"] == "IN_PROGRESS"

    # TC-OPS-16: Simulate P1 confirming hub reassignment on both vehicles -> Plan COMPLETED!
    p1_repo.vehicles[v1_id].hub_id = "HUB_LIBRARY"
    p1_repo.vehicles[v1_id].status = VehicleStatus.AVAILABLE
    p1_repo.vehicles[v2_id].hub_id = "HUB_LIBRARY"
    p1_repo.vehicles[v2_id].status = VehicleStatus.AVAILABLE

    completed = p4_client.patch(
        f"/api/v1/operations/redistribution-plans/{plan_id}/status",
        json={"action": "complete", "reason": "P1 confirmed hub assignments."},
    )
    assert completed.status_code == 200
    assert completed.json()["status"] == "COMPLETED"
    assert completed.json()["sync_status"] == "SYNCED"

