"""Tests for UC-P4-02: Manage Operational Incident."""

from __future__ import annotations

from backend.mobility import repository as p1_repo


def test_tc_ops_05_06_create_deduplicate_and_auto_escalate_incident(p4_client):
    # Verify P1 EV-001 status before incident creation
    assert p1_repo.vehicles["EV-001"].status.value == "Available"

    payload = {
        "event_type": "VehicleFaultReported",
        "incident_type": "VEHICLE_FAILURE",
        "severity_hint": "LOW",
        "hub_id": "HUB_METRO",
        "resource_type": "VEHICLE",
        "resource_id": "EV-001",
        "source": "IOT_SIMULATOR",
        "description": "Intermittent motor controller temperature spike.",
    }

    r1 = p4_client.post("/api/v1/operations/incidents/events", json=payload)
    assert r1.status_code == 201
    inc1 = r1.json()
    assert inc1["deduplicated"] is False
    assert inc1["occurrence_count"] == 1
    assert inc1["severity"] == "LOW"
    inc_id = inc1["incident_id"]

    # Boundary check: creating incident must NOT alter P1 vehicle status
    assert p1_repo.vehicles["EV-001"].status.value == "Available"

    # 2nd duplicate event -> deduplicated, occurrence_count = 2
    r2 = p4_client.post("/api/v1/operations/incidents/events", json=payload)
    assert r2.status_code == 201
    assert r2.json()["incident_id"] == inc_id
    assert r2.json()["deduplicated"] is True
    assert r2.json()["occurrence_count"] == 2

    # 3rd duplicate event -> automatic severity escalation LOW -> MEDIUM (NIFR-OPS-03)
    r3 = p4_client.post("/api/v1/operations/incidents/events", json=payload)
    assert r3.status_code == 201
    inc3 = r3.json()
    assert inc3["incident_id"] == inc_id
    assert inc3["occurrence_count"] == 3
    assert inc3["severity"] == "MEDIUM"
    assert inc3["escalated"] is True
    assert len(inc3["events"]) == 3


def test_tc_ops_07_08_09_lifecycle_validation_resolve_close_and_reopen(p4_client):
    created = p4_client.post(
        "/api/v1/operations/incidents",
        json={
            "incident_type": "CHARGER_FAILURE",
            "severity": "HIGH",
            "title": "Connector latch stuck at CP-LIB-02",
            "description": "Connector lock pin jammed.",
            "hub_id": "HUB_LIBRARY",
            "resource_type": "CHARGING_POINT",
            "resource_id": "CP-LIB-02",
        },
    ).json()
    inc_id = created["incident_id"]

    # TC-OPS-07: Invalid direct transition NEW -> CLOSED rejected with 409
    bad_close = p4_client.patch(
        f"/api/v1/operations/incidents/{inc_id}",
        json={"action": "close", "root_cause": "Pin", "resolution_summary": "Fixed"},
    )
    assert bad_close.status_code == 409

    # Valid: NEW -> ACKNOWLEDGED -> INVESTIGATING -> MITIGATED
    ack = p4_client.patch(
        f"/api/v1/operations/incidents/{inc_id}",
        json={"action": "acknowledge", "owner_id": "OP-05", "owner_name": "Tech Lan"},
    )
    assert ack.status_code == 200
    assert ack.json()["status"] == "ACKNOWLEDGED"
    assert ack.json()["owner_name"] == "Tech Lan"

    inv = p4_client.patch(
        f"/api/v1/operations/incidents/{inc_id}",
        json={"action": "start_investigation", "note": "Disassembling latch actuator."},
    )
    assert inv.status_code == 200
    assert inv.json()["status"] == "INVESTIGATING"

    mit = p4_client.patch(
        f"/api/v1/operations/incidents/{inc_id}",
        json={"action": "mitigate", "note": "Redirected sessions to CP-LIB-03."},
    )
    assert mit.status_code == 200
    assert mit.json()["status"] == "MITIGATED"

    # TC-OPS-08: Resolve without evidence_note / resolution_summary fails with 422
    bad_res = p4_client.patch(
        f"/api/v1/operations/incidents/{inc_id}",
        json={"action": "resolve", "resolution_summary": ""},
    )
    assert bad_res.status_code == 422

    # Valid resolve with evidence & summary
    resolved = p4_client.patch(
        f"/api/v1/operations/incidents/{inc_id}",
        json={
            "action": "resolve",
            "evidence_note": "Bench test 50 lock cycles passed (photo #441).",
            "resolution_summary": "Replaced solenoid spring and verified connector release.",
        },
    )
    assert resolved.status_code == 200
    assert resolved.json()["status"] == "RESOLVED"

    # TC-OPS-09: Reopen from RESOLVED -> INVESTIGATING
    reopened = p4_client.patch(
        f"/api/v1/operations/incidents/{inc_id}",
        json={"action": "reopen", "note": "Connector jammed again on second vehicle test."},
    )
    assert reopened.status_code == 200
    assert reopened.json()["status"] == "INVESTIGATING"

    # Re-resolve and Close (missing root_cause rejected first)
    p4_client.patch(
        f"/api/v1/operations/incidents/{inc_id}",
        json={
            "action": "resolve",
            "evidence_note": "Full actuator module swapped; verified with P3 team.",
            "resolution_summary": "Replaced entire latch assembly.",
        },
    )
    missing_rc = p4_client.patch(
        f"/api/v1/operations/incidents/{inc_id}",
        json={"action": "close", "resolution_summary": "Replaced entire latch assembly."},
    )
    assert missing_rc.status_code == 422

    closed = p4_client.patch(
        f"/api/v1/operations/incidents/{inc_id}",
        json={
            "action": "close",
            "root_cause": "Fatigued solenoid return spring due to moisture ingress.",
            "resolution_summary": "Replaced latch assembly and weather seal.",
        },
    )
    assert closed.status_code == 200
    assert closed.json()["status"] == "CLOSED"

    # Verify audit trail recorded
    audits = p4_client.get(
        "/api/v1/operations/audit-logs",
        params={"entity_type": "INCIDENT", "entity_id": inc_id},
    ).json()
    assert len(audits) >= 4


def test_incident_permission_validation_and_unlinked_intake(p4_client):
    # Anonymous -> 401
    unauth = p4_client.get(
        "/api/v1/operations/incidents", headers={"X-Actor-Role": "ANONYMOUS"}
    )
    assert unauth.status_code == 401

    # Student -> 403
    forbidden = p4_client.post(
        "/api/v1/operations/incidents",
        headers={"X-Actor-Role": "STUDENT"},
        json={
            "incident_type": "OTHER",
            "title": "Unauthorized report",
            "description": "Students cannot write P4 incidents.",
        },
    )
    assert forbidden.status_code == 403

    # Unlinked incident (missing resource_id -> unlinked=True, UC-P4-02 2a)
    unlinked = p4_client.post(
        "/api/v1/operations/incidents",
        headers={"X-Actor-Role": "OPERATOR", "X-Actor-Id": "OP-09"},
        json={
            "incident_type": "SENSOR_DATA_ISSUE",
            "title": "Intermittent gateway packet loss",
            "description": "Telemetry gateway dropped 3 packets without resourceRef.",
            "hub_id": "HUB_METRO",
        },
    )
    assert unlinked.status_code == 201
    assert unlinked.json()["unlinked"] is True
    assert unlinked.json()["severity"] == "MEDIUM"

