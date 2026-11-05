"""End-to-End Integration Test covering the 10-step MVP Demonstration Flow (Phase 7)."""

from __future__ import annotations


def test_full_10_step_mvp_operator_demonstration_flow(p4_client):
    supervisor_headers = {
        "X-Actor-Id": "SUP-01",
        "X-Actor-Name": "Operations Supervisor Phu",
        "X-Actor-Role": "SUPERVISOR",
    }

    # Steps 1-3: Operator opens Network Operations Dashboard & detects overloaded HUB_METRO (88.9% >= 80%)
    overview = p4_client.get(
        "/api/v1/operations/network/overview", headers=supervisor_headers
    ).json()
    metro = next(h for h in overview["hubs"] if h["hub_id"] == "HUB_METRO")
    assert metro["capacity_warning"] is True
    assert metro["operational_state"] == "WARNING"

    # Step 4: Open Incident at HUB_METRO and assign owner
    incidents = p4_client.get(
        "/api/v1/operations/incidents",
        params={"hub_id": "HUB_METRO", "open_only": "true"},
        headers=supervisor_headers,
    ).json()
    assert len(incidents) >= 1
    target_inc_id = incidents[0]["incident_id"]
    assigned = p4_client.patch(
        f"/api/v1/operations/incidents/{target_inc_id}",
        headers=supervisor_headers,
        json={
            "action": "assign",
            "owner_id": "OP-02",
            "owner_name": "Field Coordinator Minh",
            "note": "Prioritize Metro bay & charger inspection.",
        },
    )
    assert assigned.status_code == 200
    assert assigned.json()["status"] == "ACKNOWLEDGED"

    # Step 5: Generate Redistribution Recommendation
    rec_bundle = p4_client.post(
        "/api/v1/operations/redistribution/recommendations",
        headers=supervisor_headers,
        json={"horizon_minutes": 60},
    ).json()
    cand = rec_bundle["recommendations"][0]

    created_plan = p4_client.post(
        "/api/v1/operations/redistribution-plans",
        headers=supervisor_headers,
        json={
            "name": f"MVP Demo Balance: {cand['source_hub_id']} -> {cand['target_hub_id']}",
            "source_hub_id": cand["source_hub_id"],
            "target_hub_id": cand["target_hub_id"],
            "quantity": cand["recommended_quantity"],
            "vehicle_ids": [v["id"] for v in cand["eligible_vehicles"]],
            "submit_immediately": True,
            "snapshot_id": rec_bundle["snapshot"]["snapshot_id"],
        },
    ).json()
    assert created_plan["status"] == "PROPOSED"
    plan_id = created_plan["plan_id"]

    # Step 6: Approve Redistribution Plan
    approved = p4_client.patch(
        f"/api/v1/operations/redistribution-plans/{plan_id}/status",
        headers=supervisor_headers,
        json={"action": "approve", "reason": "Approved during live campus operations review."},
    ).json()
    assert approved["status"] == "APPROVED"

    # Step 7: Dispatch & track transfer items -> physical arrival recorded with honest PENDING P1 sync
    dispatched = p4_client.patch(
        f"/api/v1/operations/redistribution-plans/{plan_id}/status",
        headers=supervisor_headers,
        json={"action": "dispatch", "dispatch_lead": "Dispatch Van 01"},
    ).json()
    assert dispatched["status"] == "IN_PROGRESS"

    for item in dispatched["items"]:
        tracked = p4_client.patch(
            f"/api/v1/operations/redistribution-plans/{plan_id}/items/{item['item_id']}",
            headers=supervisor_headers,
            json={"status": "ARRIVED", "note": "Arrived at destination bay."},
        ).json()
    assert tracked["status"] == "IN_PROGRESS"
    assert tracked["sync_status"] == "PENDING"

    # Steps 8-9: Run What-if Demand Surge at HUB_METRO (+40%, 60m) & compare Baseline vs Scenario
    sim_run = p4_client.post(
        "/api/v1/simulations",
        headers=supervisor_headers,
        json={
            "name": "Metro Evening Peak Demand Surge (+40%)",
            "scenario_type": "DEMAND_SURGE",
            "target_hub_ids": ["HUB_METRO"],
            "start_offset_minutes": 0,
            "duration_minutes": 60,
            "horizon_minutes": 120,
            "step_minutes": 5,
            "parameters": {"demand_increase_pct": 40.0},
        },
    ).json()
    assert sim_run["status"] == "COMPLETED"
    assert sim_run["isolation_verified"] is True

    sim_results = p4_client.get(
        f"/api/v1/simulations/{sim_run['run_id']}/results", headers=supervisor_headers
    ).json()
    assert sim_results["scenario_kpis"]["unmet_demand"] >= sim_results["baseline_kpis"]["unmet_demand"]

    # Step 10: Save Decision & Create Redistribution Draft from recommendation
    sim_rec = next(
        r for r in sim_results["recommendations"] if r["recommendation_type"] == "REDISTRIBUTION"
    )
    dec = p4_client.post(
        f"/api/v1/simulations/{sim_run['run_id']}/decisions",
        headers=supervisor_headers,
        json={
            "decision_type": "ADOPT_MITIGATION",
            "decision_note": "Create pre-emptive draft plan for Metro evening surge.",
            "selected_recommendation_id": sim_rec["recommendation_id"],
        },
    )
    assert dec.status_code == 201

    draft = p4_client.post(
        f"/api/v1/simulations/{sim_run['run_id']}/recommendations/{sim_rec['recommendation_id']}/create-plan-draft",
        headers=supervisor_headers,
        json={"reason": "Draft generated from What-if surge analysis."},
    ).json()
    assert draft["status"] == "DRAFT"

    # Verify Audit History captured all critical actions
    audits = p4_client.get("/api/v1/operations/audit-logs", headers=supervisor_headers).json()
    recorded_actions = {a["action"] for a in audits}
    assert {
        "INCIDENT_ASSIGNED",
        "PLAN_CREATED",
        "PLAN_APPROVE",
        "PLAN_DISPATCH",
        "TRANSFER_ITEM_UPDATED",
        "SIMULATION_COMPLETED",
        "SIMULATION_DECISION_SAVED",
        "SIMULATION_RECOMMENDATION_TO_DRAFT_PLAN",
    }.issubset(recorded_actions)

