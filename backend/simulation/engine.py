"""Isolated, deterministic discrete-time-step What-if Simulation Engine (UC-P4-05 & UC-P4-06).

ABSOLUTE ISOLATION GUARANTEE (NFR-SIM-01 / BR-OPS-11):
- Operates exclusively on deep-copied plain dicts from an immutable OperationalSnapshot.
- Never imports or calls any write method on P1, P2, or P3 modules.
"""

from __future__ import annotations

import copy
from dataclasses import dataclass, field
from typing import Any

from backend.simulation.orm_models import RecommendationType, ScenarioType
from backend.simulation.schemas import ScenarioTemplateDTO, SimulationCreateRequest
from config.settings import settings

# Fixed priority order when multiple scenario event types occur at the same step (Spec UC-P4-05 6a)
EVENT_PRIORITY_ORDER: tuple[str, ...] = (
    "CHARGER_FAILURE",
    "VEHICLE_FAILURE",
    "HUB_CAPACITY_STRESS",
    "VEHICLE_CLUSTERING",
    "DEMAND_SURGE",
    "CHARGING_DEMAND_SURGE",
)


def get_scenario_templates() -> list[ScenarioTemplateDTO]:
    """Return the 5 official What-if Scenario templates required by P4 specification."""
    return [
        ScenarioTemplateDTO(
            template_id="TPL-DEMAND-SURGE",
            scenario_type=ScenarioType.DEMAND_SURGE,
            name="Metro Peak-Hour Demand Surge (+40%)",
            description="Simulates a +40% student rental arrival surge at Metro Station during peak commuter arrival.",
            default_target_hub_ids=["HUB_METRO"],
            start_offset_minutes=0,
            duration_minutes=60,
            horizon_minutes=120,
            step_minutes=5,
            parameters={
                "demand_increase_pct": 40.0,
                "charging_demand_increase_pct": 15.0,
                "vehicle_failures": 0,
                "charger_failures": 0,
                "unavailable_parking_spaces": 0,
                "clustering_inflow_vehicles": 0,
            },
        ),
        ScenarioTemplateDTO(
            template_id="TPL-CAPACITY-STRESS",
            scenario_type=ScenarioType.HUB_CAPACITY_STRESS,
            name="Hub Capacity Stress & Bay Closure",
            description="Simulates temporary bay unavailability combined with heavy incoming vehicle returns pushing occupancy above 95%.",
            default_target_hub_ids=["HUB_METRO"],
            start_offset_minutes=0,
            duration_minutes=90,
            horizon_minutes=120,
            step_minutes=5,
            parameters={
                "demand_increase_pct": -15.0,
                "charging_demand_increase_pct": 0.0,
                "vehicle_failures": 0,
                "charger_failures": 0,
                "unavailable_parking_spaces": 2,
                "clustering_inflow_vehicles": 4,
            },
        ),
        ScenarioTemplateDTO(
            template_id="TPL-CHARGING-SURGE",
            scenario_type=ScenarioType.CHARGING_DEMAND_SURGE,
            name="Campus Charging Demand Surge (+60%)",
            description="Simulates heightened low-battery fleet returns and private-EV charging demand across key hubs.",
            default_target_hub_ids=["HUB_METRO", "HUB_LIBRARY"],
            start_offset_minutes=0,
            duration_minutes=90,
            horizon_minutes=120,
            step_minutes=5,
            parameters={
                "demand_increase_pct": 10.0,
                "charging_demand_increase_pct": 60.0,
                "vehicle_failures": 0,
                "charger_failures": 0,
                "unavailable_parking_spaces": 0,
                "clustering_inflow_vehicles": 0,
            },
        ),
        ScenarioTemplateDTO(
            template_id="TPL-CHARGER-FAILURE",
            scenario_type=ScenarioType.CHARGER_FAILURE,
            name="Charging Station Partial Outage (2 Chargers Faulty)",
            description="Simulates 2 charging points going offline at target Hub(s), shifting active sessions into the priority queue.",
            default_target_hub_ids=["HUB_METRO"],
            start_offset_minutes=0,
            duration_minutes=120,
            horizon_minutes=120,
            step_minutes=5,
            parameters={
                "demand_increase_pct": 0.0,
                "charging_demand_increase_pct": 20.0,
                "vehicle_failures": 0,
                "charger_failures": 2,
                "unavailable_parking_spaces": 0,
                "clustering_inflow_vehicles": 0,
            },
        ),
        ScenarioTemplateDTO(
            template_id="TPL-VEHICLE-CLUSTERING",
            scenario_type=ScenarioType.VEHICLE_CLUSTERING,
            name="Asymmetric One-Way Vehicle Clustering",
            description="Simulates one-way morning flow draining Dormitory hubs while clustering returned vehicles at Metro & Library.",
            default_target_hub_ids=["HUB_METRO", "HUB_LIBRARY"],
            start_offset_minutes=0,
            duration_minutes=75,
            horizon_minutes=120,
            step_minutes=5,
            parameters={
                "demand_increase_pct": 25.0,
                "charging_demand_increase_pct": 10.0,
                "vehicle_failures": 0,
                "charger_failures": 0,
                "unavailable_parking_spaces": 0,
                "clustering_inflow_vehicles": 5,
            },
        ),
    ]


@dataclass
class HypotheticalHubState:
    hub_id: str
    hub_name: str
    active: bool
    usable_capacity: int
    occupied: int
    reserved: int
    available_vehicles: int
    low_battery_vehicles: int
    maintenance_vehicles: int
    base_demand_per_60m: float
    base_returns_per_60m: float
    safety_reserve: int
    total_chargers: int
    available_chargers: int
    in_use_chargers: int
    faulty_chargers: int
    charging_queue: int
    # Deterministic accumulators & telemetry
    rental_acc: float = 0.0
    return_acc: float = 0.0
    charge_req_acc: float = 0.0
    charge_done_acc: float = 0.0
    unmet_demand: int = 0
    served_demand: int = 0
    rejected_returns: int = 0
    peak_utilization_pct: float = 0.0
    peak_queue: int = 0

    def utilization_pct(self) -> float:
        if self.usable_capacity <= 0:
            return 0.0
        return round(min(100.0, (self.occupied + self.reserved) / self.usable_capacity * 100.0), 1)

    def return_slots(self) -> int:
        return max(0, self.usable_capacity - self.occupied - self.reserved)


@dataclass
class HypotheticalWorkspace:
    hubs: dict[str, HypotheticalHubState] = field(default_factory=dict)
    event_log: list[dict[str, Any]] = field(default_factory=list)
    timeline: list[dict[str, Any]] = field(default_factory=list)


class SimulationEngine:
    """Deterministic rule-based discrete-time-step What-if simulation engine."""

    engine_version: str = settings.simulation_engine_version

    def clone_hypothetical_workspace(self, snapshot_payload: dict[str, Any]) -> HypotheticalWorkspace:
        """Clone an immutable snapshot dict into an isolated HypotheticalWorkspace."""
        cloned = copy.deepcopy(snapshot_payload)
        p1 = cloned.get("p1") or {}
        p2 = cloned.get("p2") or {}
        p3 = cloned.get("p3") or {}

        vehicles_by_hub: dict[str, list[dict[str, Any]]] = {}
        for v in p1.get("vehicles", []):
            vehicles_by_hub.setdefault(v["hub_id"], []).append(v)

        points_by_hub: dict[str, list[dict[str, Any]]] = {}
        for pt in p3.get("charging_points", []):
            points_by_hub.setdefault(pt["hub_id"], []).append(pt)

        queue_by_hub: dict[str, list[dict[str, Any]]] = {}
        for q in p3.get("priority_queue", []):
            queue_by_hub.setdefault(q["hub_id"], []).append(q)

        demand_map = p2.get("hub_demand", {})
        ws = HypotheticalWorkspace()

        for h in p1.get("hubs", []):
            hid = h["id"]
            h_vehs = vehicles_by_hub.get(hid, [])
            h_pts = points_by_hub.get(hid, [])
            h_q = queue_by_hub.get(hid, [])
            dem = demand_map.get(hid, {})

            avail_vehs = sum(
                v["status"] == "Available" and v["battery_percent"] > settings.low_battery_threshold_pct
                for v in h_vehs
            )
            low_bat = sum(v["battery_percent"] <= settings.low_battery_threshold_pct for v in h_vehs)
            maint = sum(v["status"] == "Maintenance" for v in h_vehs)

            usable = int(h.get("usable_capacity", 0))
            occ = int(h.get("occupied", 0))
            res = int(h.get("reserved", 0))
            init_util = round((occ + res) / usable * 100.0, 1) if usable > 0 else 0.0

            avail_c = sum(p["status"] == "Available" for p in h_pts)
            in_use_c = sum(p["status"] == "In Use" for p in h_pts)
            faulty_c = sum(p["status"] == "Faulty" for p in h_pts)

            ws.hubs[hid] = HypotheticalHubState(
                hub_id=hid,
                hub_name=h["name"],
                active=bool(h["active"]),
                usable_capacity=usable,
                occupied=occ,
                reserved=res,
                available_vehicles=avail_vehs,
                low_battery_vehicles=low_bat,
                maintenance_vehicles=maint,
                base_demand_per_60m=float(dem.get("forecast_demand", 2 if h["active"] else 0)),
                base_returns_per_60m=float(dem.get("expected_returns", 1 if h["active"] else 0)),
                safety_reserve=int(dem.get("safety_reserve", settings.default_safety_reserve if h["active"] else 0)),
                total_chargers=len(h_pts),
                available_chargers=avail_c,
                in_use_chargers=in_use_c,
                faulty_chargers=faulty_c,
                charging_queue=len(h_q),
                peak_utilization_pct=init_util,
                peak_queue=len(h_q),
            )
        return ws

    def _simulate_trajectory(
        self,
        snapshot_payload: dict[str, Any],
        req: SimulationCreateRequest,
        apply_scenario: bool,
    ) -> HypotheticalWorkspace:
        ws = self.clone_hypothetical_workspace(snapshot_payload)
        active_hub_ids = [hid for hid, st in ws.hubs.items() if st.active]
        target_ids = (
            [hid for hid in req.target_hub_ids if hid in ws.hubs]
            if req.target_hub_ids
            else active_hub_ids
        )
        non_target_active_ids = [hid for hid in active_hub_ids if hid not in target_ids]

        params = req.parameters
        window_start = req.start_offset_minutes
        window_end = req.start_offset_minutes + req.duration_minutes
        one_shot_applied = False
        one_shot_restored = False
        charger_outage_applied: dict[str, int] = {}
        bay_closure_applied: dict[str, int] = {}

        # Record initial t=0 frame
        ws.timeline.append(self._capture_step_frame(ws, minute=0))

        t = 0
        while t < req.horizon_minutes:
            dt = min(req.step_minutes, req.horizon_minutes - t)
            if apply_scenario and params.inject_engine_error and t >= dt:
                raise RuntimeError("Injected deterministic simulation engine fault during time-step execution.")

            in_window = apply_scenario and (window_start <= t < window_end)

            # Apply one-shot disruptions in fixed EVENT_PRIORITY_ORDER at window_start
            if apply_scenario and not one_shot_applied and t >= window_start:
                one_shot_applied = True
                ws.event_log.append(
                    {
                        "minute": t,
                        "priority_order": list(EVENT_PRIORITY_ORDER),
                        "event": "SCENARIO_WINDOW_STARTED",
                        "target_hubs": target_ids,
                    }
                )
                # 1. CHARGER_FAILURE
                if params.charger_failures > 0:
                    for hid in target_ids:
                        h = ws.hubs[hid]
                        working = h.available_chargers + h.in_use_chargers
                        fail_n = min(params.charger_failures, working)
                        if fail_n > 0:
                            from_avail = min(fail_n, h.available_chargers)
                            from_in_use = fail_n - from_avail
                            h.available_chargers -= from_avail
                            h.in_use_chargers -= from_in_use
                            h.faulty_chargers += fail_n
                            # Displaced active sessions join priority queue
                            h.charging_queue += from_in_use
                            h.peak_queue = max(h.peak_queue, h.charging_queue)
                            charger_outage_applied[hid] = fail_n
                            ws.event_log.append(
                                {
                                    "minute": t,
                                    "event": "CHARGER_FAILURE",
                                    "hub_id": hid,
                                    "failed_chargers": fail_n,
                                    "displaced_to_queue": from_in_use,
                                }
                            )

                # 2. VEHICLE_FAILURE
                if params.vehicle_failures > 0:
                    for hid in target_ids:
                        h = ws.hubs[hid]
                        v_fail = min(params.vehicle_failures, h.available_vehicles)
                        if v_fail > 0:
                            h.available_vehicles -= v_fail
                            h.maintenance_vehicles += v_fail
                            ws.event_log.append(
                                {
                                    "minute": t,
                                    "event": "VEHICLE_FAILURE",
                                    "hub_id": hid,
                                    "failed_vehicles": v_fail,
                                }
                            )

                # 3. HUB_CAPACITY_STRESS (bay closure)
                if params.unavailable_parking_spaces > 0:
                    for hid in target_ids:
                        h = ws.hubs[hid]
                        empty_slots = h.return_slots()
                        close_n = min(params.unavailable_parking_spaces, empty_slots)
                        if close_n == 0 and h.usable_capacity > (h.occupied + h.reserved):
                            close_n = min(
                                params.unavailable_parking_spaces,
                                h.usable_capacity - h.occupied - h.reserved,
                            )
                        # Even if slots are tight, reduce usable capacity down to occupied+reserved
                        if close_n > 0:
                            h.usable_capacity -= close_n
                            bay_closure_applied[hid] = close_n
                            h.peak_utilization_pct = max(h.peak_utilization_pct, h.utilization_pct())
                            ws.event_log.append(
                                {
                                    "minute": t,
                                    "event": "HUB_CAPACITY_STRESS",
                                    "hub_id": hid,
                                    "closed_spaces": close_n,
                                }
                            )

            # Restore temporary charger/bay closures if scenario window ends before horizon
            if apply_scenario and one_shot_applied and not one_shot_restored and t >= window_end:
                one_shot_restored = True
                for hid, count in charger_outage_applied.items():
                    h = ws.hubs[hid]
                    h.faulty_chargers = max(0, h.faulty_chargers - count)
                    h.available_chargers += count
                for hid, count in bay_closure_applied.items():
                    h = ws.hubs[hid]
                    h.usable_capacity += count
                ws.event_log.append({"minute": t, "event": "SCENARIO_WINDOW_ENDED"})

            # Advance discrete step for each active hub
            for hid in sorted(ws.hubs.keys()):
                h = ws.hubs[hid]
                if not h.active:
                    continue

                is_target = hid in target_ids
                demand_mult = (
                    max(0.0, 1.0 + params.demand_increase_pct / 100.0)
                    if (in_window and is_target)
                    else 1.0
                )
                charge_mult = (
                    max(0.0, 1.0 + params.charging_demand_increase_pct / 100.0)
                    if (in_window and is_target)
                    else 1.0
                )

                extra_inflow_per_min = 0.0
                extra_outflow_per_min = 0.0
                if in_window and params.clustering_inflow_vehicles > 0 and req.duration_minutes > 0:
                    if is_target:
                        extra_inflow_per_min = params.clustering_inflow_vehicles / float(
                            req.duration_minutes
                        )
                    elif non_target_active_ids:
                        extra_outflow_per_min = (
                            params.clustering_inflow_vehicles
                            / float(req.duration_minutes)
                            / len(non_target_active_ids)
                        )

                # Rental arrivals during dt
                h.rental_acc += (
                    (h.base_demand_per_60m / 60.0) * demand_mult + extra_outflow_per_min
                ) * dt
                rentals_due = int(h.rental_acc + 1e-9)
                h.rental_acc -= rentals_due

                served = min(rentals_due, h.available_vehicles)
                unmet = rentals_due - served
                h.available_vehicles -= served
                h.occupied = max(0, h.occupied - served)
                h.served_demand += served
                h.unmet_demand += unmet

                # Vehicle returns during dt
                h.return_acc += ((h.base_returns_per_60m / 60.0) + extra_inflow_per_min) * dt
                returns_due = int(h.return_acc + 1e-9)
                h.return_acc -= returns_due

                accepted_returns = min(returns_due, h.return_slots())
                rejected_ret = returns_due - accepted_returns
                h.occupied += accepted_returns
                h.rejected_returns += rejected_ret
                # 75% of returned vehicles have sufficient charge; remainder need charging
                for idx in range(accepted_returns):
                    if (h.served_demand + idx) % 4 == 0:
                        h.low_battery_vehicles += 1
                        h.charging_queue += 1
                    else:
                        h.available_vehicles += 1

                # Charging queue & session progression during dt
                base_charge_rate_per_60m = max(1.0, h.low_battery_vehicles * 0.5)
                if in_window and is_target and params.charging_demand_increase_pct > 0:
                    h.charge_req_acc += (
                        (base_charge_rate_per_60m / 60.0)
                        * (charge_mult - 1.0)
                        * dt
                    )
                    extra_q = int(h.charge_req_acc + 1e-9)
                    h.charge_req_acc -= extra_q
                    h.charging_queue += extra_q

                # Complete active charging sessions (~1 session per 45 mins per active charger)
                if h.in_use_chargers > 0:
                    h.charge_done_acc += (h.in_use_chargers / 45.0) * dt
                    done_n = min(h.in_use_chargers, int(h.charge_done_acc + 1e-9))
                    h.charge_done_acc -= done_n
                    h.in_use_chargers -= done_n
                    h.available_chargers += done_n
                    restored_fleet = min(done_n, h.low_battery_vehicles)
                    h.low_battery_vehicles -= restored_fleet
                    h.available_vehicles += restored_fleet

                # Assign queued vehicles to free chargers
                assign_n = min(h.charging_queue, h.available_chargers)
                h.charging_queue -= assign_n
                h.available_chargers -= assign_n
                h.in_use_chargers += assign_n

                h.peak_utilization_pct = max(h.peak_utilization_pct, h.utilization_pct())
                h.peak_queue = max(h.peak_queue, h.charging_queue)

            t += dt
            ws.timeline.append(self._capture_step_frame(ws, minute=t))

        return ws

    @staticmethod
    def _capture_step_frame(ws: HypotheticalWorkspace, minute: int) -> dict[str, Any]:
        active = [h for h in ws.hubs.values() if h.active]
        return {
            "minute": minute,
            "available_vehicles": sum(h.available_vehicles for h in active),
            "unmet_demand_cumulative": sum(h.unmet_demand for h in active),
            "peak_utilization_pct": max((h.utilization_pct() for h in active), default=0.0),
            "available_chargers": sum(h.available_chargers for h in active),
            "charging_queue": sum(h.charging_queue for h in active),
        }

    @staticmethod
    def calculate_kpis(ws: HypotheticalWorkspace) -> dict[str, Any]:
        active = [h for h in ws.hubs.values() if h.active]
        total_chargers = sum(h.total_chargers for h in active)
        avail_chargers = sum(h.available_chargers for h in active)
        working_chargers = sum(h.available_chargers + h.in_use_chargers for h in active)
        total_queue = sum(h.charging_queue for h in active)

        charger_avail_pct = (
            round(working_chargers / total_chargers * 100.0, 1) if total_chargers > 0 else 100.0
        )
        avg_eff_util = (
            round(sum(h.utilization_pct() for h in active) / len(active), 1) if active else 0.0
        )
        peak_util = round(max((h.peak_utilization_pct for h in active), default=0.0), 1)
        est_wait_min = (
            round((total_queue / max(1, working_chargers)) * 22.0, 1) if total_queue > 0 else 0.0
        )

        # Redistribution vehicles needed across shortage hubs
        shortage_total = sum(
            max(0, h.safety_reserve - h.available_vehicles) + h.unmet_demand for h in active
        )

        return {
            "available_vehicles": sum(h.available_vehicles for h in active),
            "served_demand": sum(h.served_demand for h in active),
            "unmet_demand": sum(h.unmet_demand for h in active),
            "rejected_returns": sum(h.rejected_returns for h in active),
            "effective_utilization_pct": avg_eff_util,
            "peak_utilization_pct": peak_util,
            "available_chargers": avail_chargers,
            "working_chargers": working_chargers,
            "faulty_chargers": sum(h.faulty_chargers for h in active),
            "charger_availability_pct": charger_avail_pct,
            "charging_queue_length": total_queue,
            "estimated_wait_minutes": est_wait_min,
            "redistribution_needed_vehicles": shortage_total,
        }

    def execute(
        self, snapshot_payload: dict[str, Any], req: SimulationCreateRequest
    ) -> dict[str, Any]:
        """Run both Baseline and Scenario trajectories on isolated clones and generate recommendations."""
        baseline_ws = self._simulate_trajectory(snapshot_payload, req=req, apply_scenario=False)
        scenario_ws = self._simulate_trajectory(snapshot_payload, req=req, apply_scenario=True)

        base_kpis = self.calculate_kpis(baseline_ws)
        scen_kpis = self.calculate_kpis(scenario_ws)

        deltas = {
            key: round(scen_kpis[key] - base_kpis[key], 1)
            if isinstance(scen_kpis[key], float)
            else int(scen_kpis[key] - base_kpis[key])
            for key in base_kpis
        }

        hub_impacts: list[dict[str, Any]] = []
        for hid in sorted(scenario_ws.hubs.keys()):
            bh = baseline_ws.hubs[hid]
            sh = scenario_ws.hubs[hid]
            hub_impacts.append(
                {
                    "hub_id": hid,
                    "hub_name": sh.hub_name,
                    "active": sh.active,
                    "baseline": {
                        "available_vehicles": bh.available_vehicles,
                        "unmet_demand": bh.unmet_demand,
                        "rejected_returns": bh.rejected_returns,
                        "effective_utilization_pct": bh.utilization_pct(),
                        "peak_utilization_pct": bh.peak_utilization_pct,
                        "available_chargers": bh.available_chargers,
                        "faulty_chargers": bh.faulty_chargers,
                        "charging_queue": bh.charging_queue,
                    },
                    "scenario": {
                        "available_vehicles": sh.available_vehicles,
                        "unmet_demand": sh.unmet_demand,
                        "rejected_returns": sh.rejected_returns,
                        "effective_utilization_pct": sh.utilization_pct(),
                        "peak_utilization_pct": sh.peak_utilization_pct,
                        "available_chargers": sh.available_chargers,
                        "faulty_chargers": sh.faulty_chargers,
                        "charging_queue": sh.charging_queue,
                        "return_slots_remaining": sh.return_slots(),
                    },
                    "delta": {
                        "available_vehicles": sh.available_vehicles - bh.available_vehicles,
                        "unmet_demand": sh.unmet_demand - bh.unmet_demand,
                        "peak_utilization_pct": round(
                            sh.peak_utilization_pct - bh.peak_utilization_pct, 1
                        ),
                        "available_chargers": sh.available_chargers - bh.available_chargers,
                        "charging_queue": sh.charging_queue - bh.charging_queue,
                    },
                }
            )

        # Merge baseline & scenario timeline
        combined_timeline: list[dict[str, Any]] = []
        for b_step, s_step in zip(baseline_ws.timeline, scenario_ws.timeline):
            combined_timeline.append(
                {
                    "minute": s_step["minute"],
                    "baseline": b_step,
                    "scenario": s_step,
                }
            )

        recommendations = self._generate_recommendations(
            baseline_ws=baseline_ws,
            scenario_ws=scenario_ws,
            base_kpis=base_kpis,
            scen_kpis=scen_kpis,
        )

        return {
            "baseline_kpis": base_kpis,
            "scenario_kpis": scen_kpis,
            "deltas": deltas,
            "hub_impacts": hub_impacts,
            "timeline_series": combined_timeline,
            "execution_log": scenario_ws.event_log,
            "recommendations": recommendations,
        }

    def _generate_recommendations(
        self,
        baseline_ws: HypotheticalWorkspace,
        scenario_ws: HypotheticalWorkspace,
        base_kpis: dict[str, Any],
        scen_kpis: dict[str, Any],
    ) -> list[dict[str, Any]]:
        recs: list[dict[str, Any]] = []
        active_hubs = [h for h in scenario_ws.hubs.values() if h.active]

        # 1. Redistribution recommendations for hubs with unmet demand or depleted fleet
        surplus_hubs = sorted(
            [h for h in active_hubs if (h.available_vehicles - h.safety_reserve) > 0],
            key=lambda h: (-(h.available_vehicles - h.safety_reserve), h.hub_id),
        )
        deficit_hubs = sorted(
            [
                h
                for h in active_hubs
                if h.unmet_demand > 0 or h.available_vehicles < h.safety_reserve
            ],
            key=lambda h: (-(h.unmet_demand + max(0, h.safety_reserve - h.available_vehicles)), h.hub_id),
        )

        for tgt in deficit_hubs:
            needed = tgt.unmet_demand + max(0, tgt.safety_reserve - tgt.available_vehicles)
            if needed <= 0:
                continue
            donor = next((s for s in surplus_hubs if s.hub_id != tgt.hub_id), None)
            if donor is not None:
                donor_surplus = max(1, donor.available_vehicles - donor.safety_reserve)
                # Ensure at least 1 if donor has any vehicle above 0 for draft creation, capped by slots
                slots_cap = max(1, tgt.return_slots())
                suggest_qty = max(1, min(donor_surplus, needed, slots_cap, settings.default_dispatch_capacity))
                recs.append(
                    {
                        "recommendation_type": RecommendationType.REDISTRIBUTION.value,
                        "priority": 1,
                        "priority_label": "HIGH" if tgt.unmet_demand >= 2 else "MEDIUM",
                        "title": f"Pre-position {suggest_qty} vehicle(s) from {donor.hub_name} to {tgt.hub_name}",
                        "rationale": (
                            f"Scenario increases unmet demand at {tgt.hub_name} to {tgt.unmet_demand} "
                            f"(baseline: {baseline_ws.hubs[tgt.hub_id].unmet_demand}) while {donor.hub_name} "
                            f"retains {donor.available_vehicles} available vehicles (safety reserve={donor.safety_reserve})."
                        ),
                        "input_metrics": {
                            "target_hub_id": tgt.hub_id,
                            "source_hub_id": donor.hub_id,
                            "scenario_unmet_demand": tgt.unmet_demand,
                            "donor_available_vehicles": donor.available_vehicles,
                            "target_return_slots": tgt.return_slots(),
                        },
                        "constraint_checks": [
                            {
                                "code": "DONOR_RESERVE_CHECK",
                                "passed": (donor.available_vehicles - suggest_qty) >= donor.safety_reserve,
                                "detail": f"Donor {donor.hub_id} retains ≥ {donor.safety_reserve} safety reserve.",
                            },
                            {
                                "code": "TARGET_ACTIVE_AND_CAPACITY",
                                "passed": tgt.active and tgt.return_slots() >= suggest_qty,
                                "detail": f"Target {tgt.hub_id} active={tgt.active}, return_slots={tgt.return_slots()}.",
                            },
                        ],
                        "expected_impact": {
                            "unmet_demand_reduction": min(tgt.unmet_demand, suggest_qty),
                            "fleet_added_at_target": suggest_qty,
                        },
                        "action_payload": {
                            "source_hub_id": donor.hub_id,
                            "target_hub_id": tgt.hub_id,
                            "quantity": suggest_qty,
                        },
                    }
                )

        # 2. Capacity stress / overflow mitigation
        for h in active_hubs:
            if h.peak_utilization_pct >= 85.0 or h.rejected_returns > 0:
                relief_hub = next(
                    (
                        alt
                        for alt in sorted(active_hubs, key=lambda x: (x.utilization_pct(), x.hub_id))
                        if alt.hub_id != h.hub_id and alt.return_slots() >= 2
                    ),
                    None,
                )
                if relief_hub is not None:
                    relocate_qty = min(3, max(1, h.available_vehicles - h.safety_reserve), relief_hub.return_slots())
                    rec_type = (
                        RecommendationType.REDISTRIBUTION.value
                        if relocate_qty >= 1 and h.available_vehicles > h.safety_reserve
                        else RecommendationType.CAPACITY_MITIGATION.value
                    )
                    recs.append(
                        {
                            "recommendation_type": rec_type,
                            "priority": 2,
                            "priority_label": "HIGH" if h.peak_utilization_pct >= 95.0 else "MEDIUM",
                            "title": (
                                f"Relieve {h.hub_name} dock saturation ({h.peak_utilization_pct}% peak) "
                                f"toward {relief_hub.hub_name}"
                            ),
                            "rationale": (
                                f"{h.hub_name} reaches {h.peak_utilization_pct}% peak effective utilization "
                                f"with {h.rejected_returns} overflow return(s). Diverting vehicles/returns to "
                                f"{relief_hub.hub_name} ({relief_hub.return_slots()} free slots) restores return buffer."
                            ),
                            "input_metrics": {
                                "congested_hub_id": h.hub_id,
                                "peak_utilization_pct": h.peak_utilization_pct,
                                "rejected_returns": h.rejected_returns,
                                "relief_hub_id": relief_hub.hub_id,
                            },
                            "constraint_checks": [
                                {
                                    "code": "RELIEF_HUB_CAPACITY",
                                    "passed": relief_hub.return_slots() >= max(1, relocate_qty),
                                    "detail": f"{relief_hub.hub_id} has {relief_hub.return_slots()} open return bays.",
                                }
                            ],
                            "expected_impact": {
                                "utilization_reduction_pct": round(
                                    max(1, relocate_qty) / max(1, h.usable_capacity) * 100.0, 1
                                ),
                                "overflow_prevented": h.rejected_returns,
                            },
                            "action_payload": {
                                "source_hub_id": h.hub_id,
                                "target_hub_id": relief_hub.hub_id,
                                "quantity": max(1, relocate_qty),
                            },
                        }
                    )

        # 3. Charging queue / charger fault mitigation
        if (
            scen_kpis["charging_queue_length"] > base_kpis["charging_queue_length"]
            or scen_kpis["faulty_chargers"] > base_kpis["faulty_chargers"]
        ):
            recs.append(
                {
                    "recommendation_type": RecommendationType.CHARGING_POLICY.value,
                    "priority": 2 if scen_kpis["faulty_chargers"] > base_kpis["faulty_chargers"] else 3,
                    "priority_label": "HIGH" if scen_kpis["estimated_wait_minutes"] >= 25 else "MEDIUM",
                    "title": "Coordinate P3 Smart Charging cap (80% SoC) & technician dispatch",
                    "rationale": (
                        f"Charging queue rises from {base_kpis['charging_queue_length']} to "
                        f"{scen_kpis['charging_queue_length']} (est. wait {scen_kpis['estimated_wait_minutes']} min; "
                        f"faulty chargers: {scen_kpis['faulty_chargers']}). Advisory sent to P3 without mutating queue directly."
                    ),
                    "input_metrics": {
                        "baseline_queue": base_kpis["charging_queue_length"],
                        "scenario_queue": scen_kpis["charging_queue_length"],
                        "faulty_chargers": scen_kpis["faulty_chargers"],
                        "estimated_wait_minutes": scen_kpis["estimated_wait_minutes"],
                    },
                    "constraint_checks": [
                        {
                            "code": "P3_BOUNDARY_RESPECTED",
                            "passed": True,
                            "detail": "Advisory recommendation only; P3 retains exclusive control of ChargingSession and PriorityQueue.",
                        }
                    ],
                    "expected_impact": {
                        "estimated_wait_reduction_minutes": round(
                            scen_kpis["estimated_wait_minutes"] * 0.3, 1
                        )
                    },
                    "action_payload": {"advisory_target": "P3_CHARGING", "soc_cap_pct": 80},
                }
            )

        if not recs:
            recs.append(
                {
                    "recommendation_type": RecommendationType.CAPACITY_MITIGATION.value,
                    "priority": 3,
                    "priority_label": "LOW",
                    "title": "Maintain current fleet posture (Network absorbs scenario within thresholds)",
                    "rationale": (
                        "Simulated KPIs remain within safe capacity and availability margins; "
                        "no immediate fleet transfer is required."
                    ),
                    "input_metrics": {
                        "unmet_demand": scen_kpis["unmet_demand"],
                        "peak_utilization_pct": scen_kpis["peak_utilization_pct"],
                    },
                    "constraint_checks": [
                        {
                            "code": "THRESHOLD_CHECK",
                            "passed": True,
                            "detail": "All hubs remain within manageable operating bounds.",
                        }
                    ],
                    "expected_impact": {"operational_disruption": 0},
                    "action_payload": {},
                }
            )

        recs.sort(key=lambda r: (r["priority"], r["title"]))
        return recs

