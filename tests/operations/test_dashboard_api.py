"""Tests for UC-P4-01: Monitor Network Operations Overview."""

from __future__ import annotations

from backend.mobility import repository as p1_repo
from backend.mobility.models import ParkingStatus
from backend.operations import router as ops_router
from backend.operations.adapters import (
    P1MobilityAdapter,
    SeededP2ReservationAdapter,
    SeededP3ChargingAdapter,
)
from backend.operations.dashboard_service import OperationsDashboardService


def test_tc_ops_01_dashboard_aggregates_all_sources_and_hub_detail(p4_client):
    res = p4_client.get("/api/v1/operations/network/overview")
    assert res.status_code == 200
    body = res.json()

    assert body["generated_at"]
    assert body["source_freshness"]["P1"]["status"] == "FRESH"
    assert body["source_freshness"]["P1"]["source_mode"] == "LIVE_MODULE"
    assert body["source_freshness"]["P2"]["is_simulated_fixture"] is True
    assert body["source_freshness"]["P3"]["is_simulated_fixture"] is True

    summary = body["summary"]
    assert summary["total_hubs"] == 5
    assert summary["active_hubs"] == 4
    assert summary["inactive_hubs"] == 1
    assert summary["capacity_warnings"] >= 2
    assert summary["open_incidents"] == 3
    assert summary["charging"]["total_points"] > 0
    assert summary["charging"]["faulty"] >= 1
    assert summary["charging"]["priority_queue"]["queued_count"] >= 1
    assert len(body["low_battery_vehicles"]) >= 3

    # Filter by zone and status
    filtered = p4_client.get(
        "/api/v1/operations/network/overview",
        params={"zone": "EAST_GATE", "status": "WARNING"},
    )
    assert filtered.status_code == 200
    assert [h["hub_id"] for h in filtered.json()["hubs"]] == ["HUB_METRO"]

    # Hub detail view
    detail = p4_client.get("/api/v1/operations/hubs/HUB_METRO/status")
    assert detail.status_code == 200
    detail_body = detail.json()
    assert detail_body["hub"]["id"] == "HUB_METRO"
    assert detail_body["charging"]["counts"]["Faulty"] == 1
    assert len(detail_body["incidents"]) >= 2


def test_tc_ops_02_partial_source_outage_does_not_display_fake_zeros(p4_client, monkeypatch):
    svc = OperationsDashboardService(
        p1_adapter=P1MobilityAdapter(),
        p2_adapter=SeededP2ReservationAdapter(),
        p3_adapter=SeededP3ChargingAdapter(force_unavailable_error="P3 Charging timeout"),
    )
    monkeypatch.setattr(ops_router, "dashboard_service", svc)

    res = p4_client.get("/api/v1/operations/network/overview")
    assert res.status_code == 200
    body = res.json()

    assert body["source_freshness"]["P3"]["status"] == "UNAVAILABLE"
    assert body["source_freshness"]["P1"]["status"] == "FRESH"
    # CRITICAL: Charging metrics must be None (not fake 0!) while P1/P2 continue working
    assert body["summary"]["charging"] is None
    assert body["summary"]["active_hubs"] == 4
    assert all(h["charging"] is None for h in body["hubs"])
    assert any("P3 Charging unavailable" in w for w in body["data_quality_warnings"])


def test_stale_data_flag_when_source_exceeds_freshness_threshold(p4_client, monkeypatch):
    svc = OperationsDashboardService(
        p1_adapter=P1MobilityAdapter(freshness_threshold_seconds=60, simulated_age_seconds=180),
        p2_adapter=SeededP2ReservationAdapter(),
        p3_adapter=SeededP3ChargingAdapter(freshness_threshold_seconds=60, simulated_age_seconds=120),
    )
    monkeypatch.setattr(ops_router, "dashboard_service", svc)

    res = p4_client.get("/api/v1/operations/network/overview")
    assert res.status_code == 200
    freshness = res.json()["source_freshness"]
    assert freshness["P1"]["status"] == "STALE"
    assert freshness["P3"]["status"] == "STALE"
    assert freshness["P2"]["status"] == "FRESH"


def test_tc_ops_03_and_04_capacity_warning_and_zero_usable_capacity(p4_client):
    # Mark all spaces at HUB_LIBRARY as Unavailable -> usable_capacity = 0
    for space in p1_repo.spaces.values():
        if space.hub_id == "HUB_LIBRARY":
            space.status = ParkingStatus.UNAVAILABLE
            space.vehicle_id = None

    res = p4_client.get("/api/v1/operations/network/overview")
    assert res.status_code == 200
    hubs_by_id = {h["hub_id"]: h for h in res.json()["hubs"]}

    # HUB_METRO is at 88.9% (>= 80% threshold) -> WARNING
    assert hubs_by_id["HUB_METRO"]["effective_utilization_pct"] == 88.9
    assert hubs_by_id["HUB_METRO"]["capacity_warning"] is True
    assert hubs_by_id["HUB_METRO"]["operational_state"] == "WARNING"

    # HUB_LIBRARY has usable_capacity = 0 -> N/A (None), no NaN/ZeroDivisionError
    assert hubs_by_id["HUB_LIBRARY"]["usable_capacity"] == 0
    assert hubs_by_id["HUB_LIBRARY"]["effective_utilization_pct"] is None
    assert hubs_by_id["HUB_LIBRARY"]["capacity_warning"] is False
    assert hubs_by_id["HUB_LIBRARY"]["capacity_status"] == "N/A"

