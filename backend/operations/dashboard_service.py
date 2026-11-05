"""UC-P4-01: Network Operations Overview and Hub Operational Detail service."""

from __future__ import annotations

from typing import Any, Optional

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.operations.adapters import (
    P1MobilityAdapter,
    SeededP2ReservationAdapter,
    SeededP3ChargingAdapter,
)
from backend.operations.orm_models import SEVERITY_RANK, IncidentORM, IncidentStatus, Severity
from backend.shared.contracts import P1MobilityPort, P2DemandPort, P3ChargingPort, SourceStatus, utc_iso
from config.settings import settings


class OperationsDashboardService:
    """Aggregates multi-source operational telemetry (P1/P2/P3 + P4 Incidents) read-only."""

    def __init__(
        self,
        p1_adapter: Optional[P1MobilityPort] = None,
        p2_adapter: Optional[P2DemandPort] = None,
        p3_adapter: Optional[P3ChargingPort] = None,
    ) -> None:
        self.p1_adapter = p1_adapter or P1MobilityAdapter()
        self.p2_adapter = p2_adapter or SeededP2ReservationAdapter()
        self.p3_adapter = p3_adapter or SeededP3ChargingAdapter()

    def get_network_overview(
        self,
        db: Session,
        hub_id: Optional[str] = None,
        zone: Optional[str] = None,
        status_filter: Optional[str] = None,
        severity_filter: Optional[str] = None,
    ) -> dict[str, Any]:
        p1_res = self.p1_adapter.read_operational_state()
        p2_res = self.p2_adapter.read_demand_signals(horizon_minutes=60)
        p3_res = self.p3_adapter.read_charging_telemetry()

        p1_ok = p1_res.freshness.status != SourceStatus.UNAVAILABLE and p1_res.data is not None
        p2_ok = p2_res.freshness.status != SourceStatus.UNAVAILABLE and p2_res.data is not None
        p3_ok = p3_res.freshness.status != SourceStatus.UNAVAILABLE and p3_res.data is not None

        # Open incidents from P4 database
        open_incidents = list(
            db.scalars(
                select(IncidentORM)
                .where(IncidentORM.status != IncidentStatus.CLOSED.value)
                .order_by(IncidentORM.opened_at.desc())
            ).all()
        )

        # Index charging data by hub when P3 is available
        points_by_hub: dict[str, list[dict[str, Any]]] = {}
        sessions_by_hub: dict[str, list[dict[str, Any]]] = {}
        queue_by_hub: dict[str, list[dict[str, Any]]] = {}
        if p3_ok and p3_res.data:
            for pt in p3_res.data.get("charging_points", []):
                points_by_hub.setdefault(pt["hub_id"], []).append(pt)
            for sess in p3_res.data.get("charging_sessions", []):
                sessions_by_hub.setdefault(sess["hub_id"], []).append(sess)
            for q in p3_res.data.get("priority_queue", []):
                queue_by_hub.setdefault(q["hub_id"], []).append(q)

        demand_by_hub: dict[str, dict[str, Any]] = (
            p2_res.data.get("hub_demand", {}) if p2_ok and p2_res.data else {}
        )

        # Build hub rows when P1 is available
        hub_rows: list[dict[str, Any]] = []
        low_battery_vehicles: list[dict[str, Any]] = []
        all_filtered_vehicles: list[dict[str, Any]] = []

        if p1_ok and p1_res.data:
            vehicles_by_hub: dict[str, list[dict[str, Any]]] = {}
            for v in p1_res.data.get("vehicles", []):
                vehicles_by_hub.setdefault(v["hub_id"], []).append(v)

            for hub in p1_res.data.get("hubs", []):
                hid = hub["id"]
                if hub_id and hid != hub_id:
                    continue
                if zone and zone.upper() != "ALL" and hub.get("zone", "").upper() != zone.upper():
                    continue

                h_vehicles = vehicles_by_hub.get(hid, [])
                rentable_count = sum(
                    v["status"] == "Available" and v["battery_percent"] > settings.low_battery_threshold_pct
                    for v in h_vehicles
                )
                low_bat_list = [v for v in h_vehicles if v.get("low_battery")]
                eff = hub.get("effective_utilization_percent")
                cap_warn = bool(hub.get("capacity_warning"))

                if not hub["active"]:
                    op_state = "INACTIVE"
                elif eff is not None and eff >= settings.critical_utilization_threshold_pct:
                    op_state = "CRITICAL"
                elif cap_warn or (eff is not None and eff >= settings.capacity_warning_threshold_pct):
                    op_state = "WARNING"
                elif hub.get("usable_capacity") == 0:
                    op_state = "UNAVAILABLE"
                else:
                    op_state = "NORMAL"

                if status_filter and status_filter.upper() != "ALL" and op_state != status_filter.upper():
                    continue

                all_filtered_vehicles.extend(h_vehicles)
                low_battery_vehicles.extend(low_bat_list)

                # Charging summary per hub (None if P3 unavailable — never fake 0!)
                if p3_ok:
                    h_pts = points_by_hub.get(hid, [])
                    h_sess = sessions_by_hub.get(hid, [])
                    h_queue = queue_by_hub.get(hid, [])
                    charger_summary: Optional[dict[str, Any]] = {
                        "total": len(h_pts),
                        "available": sum(p["status"] == "Available" for p in h_pts),
                        "in_use": sum(p["status"] == "In Use" for p in h_pts),
                        "faulty": sum(p["status"] == "Faulty" for p in h_pts),
                        "active_sessions": sum(s["state"] == "ACTIVE" for s in h_sess),
                        "queued_count": len(h_queue),
                    }
                else:
                    charger_summary = None

                # Demand summary per hub (None if P2 unavailable — never fake 0!)
                h_demand = demand_by_hub.get(hid) if p2_ok else None
                h_open_incidents = [inc for inc in open_incidents if inc.hub_id == hid]

                hub_rows.append(
                    {
                        "hub_id": hid,
                        "name": hub["name"],
                        "address": hub["address"],
                        "zone": hub.get("zone", "CAMPUS_GENERAL"),
                        "active": hub["active"],
                        "operational_state": op_state,
                        "usable_capacity": hub["usable_capacity"],
                        "total_spaces": hub["total_spaces"],
                        "occupied": hub["occupied"],
                        "reserved": hub["reserved"],
                        "available_spaces": hub["available"],
                        "unavailable_spaces": hub["unavailable"],
                        "spaces_available_for_return": hub["spaces_available_for_return"],
                        "physical_occupancy_pct": hub["physical_occupancy_percent"],
                        "effective_utilization_pct": eff,
                        "capacity_warning": cap_warn,
                        "capacity_status": hub["capacity_status"],
                        "available_vehicles": rentable_count,
                        "total_vehicles": len(h_vehicles),
                        "low_battery_vehicles": len(low_bat_list),
                        "vehicle_status_counts": {
                            st: sum(v["status"] == st for v in h_vehicles)
                            for st in ("Available", "Reserved", "In Use", "Charging", "Maintenance")
                        },
                        "charging": charger_summary,
                        "demand": h_demand,
                        "open_incident_count": len(h_open_incidents),
                    }
                )

            # Sort hubs by operational risk: CRITICAL -> WARNING -> UNAVAILABLE -> NORMAL -> INACTIVE
            risk_order = {"CRITICAL": 0, "WARNING": 1, "UNAVAILABLE": 2, "NORMAL": 3, "INACTIVE": 4}
            hub_rows.sort(
                key=lambda r: (
                    risk_order.get(r["operational_state"], 5),
                    -(r["effective_utilization_pct"] or -1),
                )
            )

        selected_hub_ids = {r["hub_id"] for r in hub_rows}

        # Aggregate network KPIs — strictly None when source is UNAVAILABLE (no fake 0s!)
        if p1_ok:
            vehicle_counts_by_status = {
                st: sum(v["status"] == st for v in all_filtered_vehicles)
                for st in ("Available", "Reserved", "In Use", "Charging", "Maintenance")
            }
            rentable_vehicles_total = sum(
                v["status"] == "Available" and v["battery_percent"] > settings.low_battery_threshold_pct
                for v in all_filtered_vehicles
            )
            p1_summary: dict[str, Any] = {
                "total_hubs": len(hub_rows),
                "active_hubs": sum(r["active"] for r in hub_rows),
                "inactive_hubs": sum(not r["active"] for r in hub_rows),
                "available_vehicles": rentable_vehicles_total,
                "total_vehicles": len(all_filtered_vehicles),
                "vehicles_by_status": vehicle_counts_by_status,
                "low_battery_count": len(low_battery_vehicles),
                "parking_spaces": {
                    "total": sum(r["total_spaces"] for r in hub_rows),
                    "usable": sum(r["usable_capacity"] for r in hub_rows),
                    "occupied": sum(r["occupied"] for r in hub_rows),
                    "reserved": sum(r["reserved"] for r in hub_rows),
                    "available": sum(r["available_spaces"] for r in hub_rows),
                    "unavailable": sum(r["unavailable_spaces"] for r in hub_rows),
                    "available_for_return": sum(r["spaces_available_for_return"] for r in hub_rows),
                },
                "capacity_warnings": sum(r["capacity_warning"] for r in hub_rows),
            }
        else:
            p1_summary = {
                "total_hubs": None,
                "active_hubs": None,
                "inactive_hubs": None,
                "available_vehicles": None,
                "total_vehicles": None,
                "vehicles_by_status": None,
                "low_battery_count": None,
                "parking_spaces": None,
                "capacity_warnings": None,
            }

        if p3_ok and p3_res.data:
            pts = [
                p
                for p in p3_res.data.get("charging_points", [])
                if (not hub_id or p["hub_id"] == hub_id)
                and (not p1_ok or p["hub_id"] in selected_hub_ids or not (zone or status_filter))
            ]
            sesses = [
                s
                for s in p3_res.data.get("charging_sessions", [])
                if (not hub_id or s["hub_id"] == hub_id)
                and (not p1_ok or s["hub_id"] in selected_hub_ids or not (zone or status_filter))
            ]
            q_items = [
                q
                for q in p3_res.data.get("priority_queue", [])
                if (not hub_id or q["hub_id"] == hub_id)
                and (not p1_ok or q["hub_id"] in selected_hub_ids or not (zone or status_filter))
            ]
            charging_summary: Optional[dict[str, Any]] = {
                "total_points": len(pts),
                "available": sum(p["status"] == "Available" for p in pts),
                "in_use": sum(p["status"] == "In Use" for p in pts),
                "faulty": sum(p["status"] == "Faulty" for p in pts),
                "active_sessions": sum(s["state"] == "ACTIVE" for s in sesses),
                "scheduled_sessions": sum(s["state"] == "SCHEDULED" for s in sesses),
                "priority_queue": {
                    "queued_count": len(q_items),
                    "booking_priority_count": sum(bool(q.get("has_upcoming_booking")) for q in q_items),
                    "low_battery_priority_count": sum(
                        q.get("battery_percent", 100) <= settings.low_battery_threshold_pct
                        for q in q_items
                    ),
                    "max_estimated_wait_minutes": max(
                        (q.get("estimated_wait_minutes", 0) for q in q_items), default=0
                    ),
                },
            }
        else:
            charging_summary = None

        if p2_ok and p2_res.data:
            dem_items = [
                d
                for hid, d in demand_by_hub.items()
                if (not hub_id or hid == hub_id)
                and (not p1_ok or hid in selected_hub_ids or not (zone or status_filter))
            ]
            demand_summary: Optional[dict[str, Any]] = {
                "active_reservations": sum(d["active_reservations"] for d in dem_items),
                "active_trips": sum(d["active_trips"] for d in dem_items),
                "forecast_demand_60m": sum(d["forecast_demand"] for d in dem_items),
                "expected_returns_60m": sum(d["expected_returns"] for d in dem_items),
            }
        else:
            demand_summary = None

        # Filter open incidents by hub/severity if requested
        filtered_incidents = [
            inc
            for inc in open_incidents
            if (not hub_id or inc.hub_id == hub_id)
            and (
                not severity_filter
                or severity_filter.upper() == "ALL"
                or inc.severity == severity_filter.upper()
            )
        ]

        # Build unified Priority Alerts list (Incidents + Capacity Warnings + Faulty Chargers + Low Battery)
        alerts: list[dict[str, Any]] = []
        for inc in filtered_incidents:
            alerts.append(
                {
                    "alert_id": f"ALT-INC-{inc.incident_id}",
                    "kind": "INCIDENT",
                    "severity": inc.severity,
                    "hub_id": inc.hub_id,
                    "resource_id": inc.resource_id or inc.incident_id,
                    "incident_id": inc.incident_id,
                    "title": inc.title,
                    "description": f"{inc.status} · {inc.description}",
                    "timestamp": utc_iso(inc.last_seen_at),
                }
            )

        for row in hub_rows:
            if row["capacity_warning"]:
                sev = (
                    Severity.CRITICAL.value
                    if (row["effective_utilization_pct"] or 0) >= settings.critical_utilization_threshold_pct
                    else Severity.MEDIUM.value
                )
                if not severity_filter or severity_filter.upper() in {"ALL", sev}:
                    alerts.append(
                        {
                            "alert_id": f"ALT-CAP-{row['hub_id']}",
                            "kind": "CAPACITY_WARNING",
                            "severity": sev,
                            "hub_id": row["hub_id"],
                            "resource_id": row["hub_id"],
                            "incident_id": None,
                            "title": f"{row['name']} Capacity Warning",
                            "description": (
                                f"Effective utilization {row['effective_utilization_pct']}% "
                                f"(threshold ≥ {settings.capacity_warning_threshold_pct:.0f}%)"
                            ),
                            "timestamp": utc_iso(),
                        }
                    )

        alerts.sort(
            key=lambda a: -SEVERITY_RANK.get(Severity(a["severity"]), 0)
            if a["severity"] in Severity._value2member_map_
            else 0
        )

        incident_severity_counts = {
            sev.value: sum(inc.severity == sev.value for inc in filtered_incidents)
            for sev in Severity
        }

        warnings = [*p1_res.warnings, *p2_res.warnings, *p3_res.warnings]

        return {
            "generated_at": utc_iso(),
            "filters_applied": {
                "hub_id": hub_id,
                "zone": zone or "ALL",
                "status": status_filter or "ALL",
                "severity": severity_filter or "ALL",
            },
            "source_freshness": {
                "P1": p1_res.freshness.model_dump(),
                "P2": p2_res.freshness.model_dump(),
                "P3": p3_res.freshness.model_dump(),
            },
            "summary": {
                **p1_summary,
                "charging": charging_summary,
                "demand": demand_summary,
                "open_incidents": len(filtered_incidents),
                "open_incidents_by_severity": incident_severity_counts,
            },
            "hubs": hub_rows,
            "low_battery_vehicles": low_battery_vehicles,
            "priority_alerts": alerts[:20],
            "data_quality_warnings": warnings,
            "available_zones": sorted(set(settings.hub_zones.values())),
        }

    def get_hub_detail(self, db: Session, hub_id: str) -> dict[str, Any]:
        """Return detailed operational view of a single Hub across P1, P2, P3, and P4."""
        p1_res = self.p1_adapter.read_operational_state()
        if p1_res.freshness.status == SourceStatus.UNAVAILABLE or p1_res.data is None:
            raise HTTPException(status_code=503, detail="P1 Mobility source is currently unavailable.")

        hub = next((h for h in p1_res.data.get("hubs", []) if h["id"] == hub_id), None)
        if hub is None:
            raise HTTPException(status_code=404, detail=f"Hub '{hub_id}' not found.")

        p2_res = self.p2_adapter.read_demand_signals(horizon_minutes=60)
        p3_res = self.p3_adapter.read_charging_telemetry()

        vehicles = [v for v in p1_res.data.get("vehicles", []) if v["hub_id"] == hub_id]
        spaces = [s for s in p1_res.data.get("parking_spaces", []) if s["hub_id"] == hub_id]

        p3_ok = p3_res.freshness.status != SourceStatus.UNAVAILABLE and p3_res.data is not None
        charging_detail: Optional[dict[str, Any]] = None
        if p3_ok and p3_res.data:
            c_points = [p for p in p3_res.data.get("charging_points", []) if p["hub_id"] == hub_id]
            c_sessions = [s for s in p3_res.data.get("charging_sessions", []) if s["hub_id"] == hub_id]
            c_queue = [q for q in p3_res.data.get("priority_queue", []) if q["hub_id"] == hub_id]
            charging_detail = {
                "points": c_points,
                "sessions": c_sessions,
                "priority_queue": c_queue,
                "counts": {
                    "Available": sum(p["status"] == "Available" for p in c_points),
                    "In Use": sum(p["status"] == "In Use" for p in c_points),
                    "Faulty": sum(p["status"] == "Faulty" for p in c_points),
                },
            }

        p2_ok = p2_res.freshness.status != SourceStatus.UNAVAILABLE and p2_res.data is not None
        demand_detail = (
            p2_res.data.get("hub_demand", {}).get(hub_id) if p2_ok and p2_res.data else None
        )

        incidents = list(
            db.scalars(
                select(IncidentORM)
                .where(IncidentORM.hub_id == hub_id)
                .order_by(IncidentORM.opened_at.desc())
            ).all()
        )

        return {
            "generated_at": utc_iso(),
            "source_freshness": {
                "P1": p1_res.freshness.model_dump(),
                "P2": p2_res.freshness.model_dump(),
                "P3": p3_res.freshness.model_dump(),
            },
            "hub": hub,
            "vehicles": vehicles,
            "parking_spaces": spaces,
            "charging": charging_detail,
            "demand": demand_detail,
            "incidents": [
                {
                    "incident_id": i.incident_id,
                    "incident_type": i.incident_type,
                    "severity": i.severity,
                    "status": i.status,
                    "title": i.title,
                    "resource_id": i.resource_id,
                    "owner_name": i.owner_name,
                    "opened_at": utc_iso(i.opened_at),
                }
                for i in incidents
            ],
        }

