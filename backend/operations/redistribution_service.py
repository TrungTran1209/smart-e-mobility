"""UC-P4-03 & UC-P4-04: Vehicle Redistribution Recommendation, Approval & Dispatch Tracking."""

from __future__ import annotations

import uuid
from typing import Any, Optional

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.operations.adapters import (
    P1MobilityAdapter,
    SeededP2ReservationAdapter,
    SeededP3ChargingAdapter,
)
from backend.operations.audit_service import create_notification, record_audit
from backend.operations.orm_models import (
    OperationalSnapshotORM,
    PlanStatus,
    RedistributionPlanORM,
    SyncStatus,
    TransferItemORM,
    TransferItemStatus,
)
from backend.operations.schemas import (
    RedistributionGenerateRequest,
    RedistributionPlanCreateRequest,
    RedistributionPlanEditRequest,
    RedistributionPlanStatusRequest,
    TransferItemUpdateRequest,
)
from backend.operations.snapshot_service import SnapshotService
from backend.shared.auth import ActorContext
from backend.shared.contracts import P1MobilityPort, P2DemandPort, P3ChargingPort, SourceStatus, utc_iso, utc_now
from config.settings import settings


def _next_plan_id(db: Session) -> str:
    count = len(db.scalars(select(RedistributionPlanORM.plan_id)).all())
    return f"RDP-2026-{count + 1:04d}-{uuid.uuid4().hex[:4].upper()}"


def _new_item_id() -> str:
    return f"TRF-{uuid.uuid4().hex[:10].upper()}"


def serialize_plan(plan: RedistributionPlanORM) -> dict[str, Any]:
    return {
        "plan_id": plan.plan_id,
        "name": plan.name,
        "status": plan.status,
        "horizon_minutes": plan.horizon_minutes,
        "snapshot_id": plan.snapshot_id,
        "source_hub_id": plan.source_hub_id,
        "target_hub_id": plan.target_hub_id,
        "recommended_quantity": plan.recommended_quantity,
        "estimated_duration_minutes": plan.estimated_duration_minutes,
        "duration_is_estimated": True,
        "projected_utilization_pct": plan.projected_utilization_pct,
        "expected_shortage_reduction": plan.expected_shortage_reduction,
        "rationale": plan.rationale,
        "constraint_checks": plan.constraint_checks,
        "reason": plan.reason,
        "rejection_or_cancel_reason": plan.rejection_or_cancel_reason,
        "dispatch_lead": plan.dispatch_lead,
        "sync_status": plan.sync_status,
        "source_run_id": plan.source_run_id,
        "source_recommendation_id": plan.source_recommendation_id,
        "created_by": plan.created_by,
        "updated_by": plan.updated_by,
        "approved_by": plan.approved_by,
        "created_at": utc_iso(plan.created_at),
        "updated_at": utc_iso(plan.updated_at),
        "approved_at": utc_iso(plan.approved_at) if plan.approved_at else None,
        "completed_at": utc_iso(plan.completed_at) if plan.completed_at else None,
        "version": plan.version,
        "items": [
            {
                "item_id": item.item_id,
                "plan_id": item.plan_id,
                "vehicle_id": item.vehicle_id,
                "vehicle_type": item.vehicle_type,
                "battery_percent": item.battery_percent,
                "source_hub_id": item.source_hub_id,
                "target_hub_id": item.target_hub_id,
                "status": item.status,
                "p1_sync_status": item.p1_sync_status,
                "assigned_to": item.assigned_to,
                "planned_departure": utc_iso(item.planned_departure) if item.planned_departure else None,
                "actual_departure": utc_iso(item.actual_departure) if item.actual_departure else None,
                "actual_arrival": utc_iso(item.actual_arrival) if item.actual_arrival else None,
                "note": item.note,
                "exception_reason": item.exception_reason,
            }
            for item in plan.items
        ],
    }


class RedistributionService:
    """Analyzes supply-demand imbalance and orchestrates RedistributionPlan lifecycle."""

    def __init__(
        self,
        p1_adapter: Optional[P1MobilityPort] = None,
        p2_adapter: Optional[P2DemandPort] = None,
        p3_adapter: Optional[P3ChargingPort] = None,
    ) -> None:
        self.p1_adapter = p1_adapter or P1MobilityAdapter()
        self.p2_adapter = p2_adapter or SeededP2ReservationAdapter()
        self.p3_adapter = p3_adapter or SeededP3ChargingAdapter()
        self.snapshot_service = SnapshotService(
            p1_adapter=self.p1_adapter,
            p2_adapter=self.p2_adapter,
            p3_adapter=self.p3_adapter,
        )

    def _active_allocated_vehicle_ids(
        self, db: Session, exclude_plan_id: Optional[str] = None
    ) -> set[str]:
        stmt = (
            select(TransferItemORM.vehicle_id, TransferItemORM.plan_id, TransferItemORM.status)
            .join(RedistributionPlanORM, RedistributionPlanORM.plan_id == TransferItemORM.plan_id)
            .where(
                RedistributionPlanORM.status.in_(
                    [PlanStatus.APPROVED.value, PlanStatus.IN_PROGRESS.value]
                )
            )
        )
        allocated: set[str] = set()
        for vid, pid, item_status in db.execute(stmt).all():
            if exclude_plan_id and pid == exclude_plan_id:
                continue
            if item_status not in {TransferItemStatus.CANCELLED.value}:
                allocated.add(vid)
        return allocated

    @staticmethod
    def _is_vehicle_eligible(vehicle: dict[str, Any], allocated_ids: set[str]) -> tuple[bool, str]:
        vid = vehicle["id"]
        if vid in allocated_ids:
            return False, "already_allocated"
        if vehicle.get("status") != "Available":
            return False, "not_available"
        bat = vehicle.get("battery_percent")
        if not isinstance(bat, (int, float)) or bat < 0 or bat > 100:
            return False, "invalid_battery"
        if bat <= settings.low_battery_threshold_pct:
            return False, "low_battery"
        return True, "eligible"

    def generate_recommendations(
        self,
        db: Session,
        req: RedistributionGenerateRequest,
        actor: ActorContext,
    ) -> dict[str, Any]:
        snapshot = self.snapshot_service.capture_snapshot(
            db=db, horizon_minutes=req.horizon_minutes, require_p1=True
        )
        p1_data = snapshot.payload["p1"]
        p2_data = snapshot.payload.get("p2") or {}
        p1_fresh = SnapshotService.is_snapshot_fresh(snapshot)

        hub_demand_map: dict[str, dict[str, Any]] = p2_data.get("hub_demand", {})
        travel_map: dict[str, int] = p2_data.get("travel_minutes", {})
        allocated_ids = self._active_allocated_vehicle_ids(db)
        dispatch_cap = req.dispatch_capacity_override or settings.default_dispatch_capacity

        vehicles_by_hub: dict[str, list[dict[str, Any]]] = {}
        for v in p1_data.get("vehicles", []):
            vehicles_by_hub.setdefault(v["hub_id"], []).append(v)

        hub_gaps: list[dict[str, Any]] = []
        excluded_notes: list[str] = []

        for hub in p1_data.get("hubs", []):
            hid = hub["id"]
            if req.hub_ids and hid not in req.hub_ids:
                continue

            h_vehicles = vehicles_by_hub.get(hid, [])
            eligible_list: list[dict[str, Any]] = []
            excluded_counts = {
                "low_battery": 0,
                "not_available": 0,
                "invalid_battery": 0,
                "already_allocated": 0,
            }
            for v in h_vehicles:
                ok, reason_key = self._is_vehicle_eligible(v, allocated_ids)
                if ok:
                    eligible_list.append(v)
                else:
                    excluded_counts[reason_key] = excluded_counts.get(reason_key, 0) + 1

            eligible_list.sort(key=lambda item: (-item["battery_percent"], item["id"]))
            avail_count = len(eligible_list)

            dem_entry = hub_demand_map.get(hid, {})
            if req.demand_overrides and hid in req.demand_overrides:
                forecast_demand = max(0, int(req.demand_overrides[hid]))
                demand_source = "OPERATOR_INPUT"
            elif dem_entry:
                forecast_demand = int(dem_entry.get("forecast_demand", 0))
                demand_source = "P2_SEED_ASSUMED"
            else:
                forecast_demand = 0
                demand_source = "DEFAULT_ZERO"

            safety_reserve = (
                req.safety_reserve_override
                if req.safety_reserve_override is not None
                else int(dem_entry.get("safety_reserve", settings.default_safety_reserve))
            )
            if not hub["active"]:
                safety_reserve = 0
                forecast_demand = 0

            # Exact Spec Section 6.2 formulas:
            # TargetFleet = ForecastDemand + SafetyReserve
            # Surplus = max(0, AvailableVehicles - TargetFleet)
            # Shortage = max(0, TargetFleet - AvailableVehicles)
            target_fleet = forecast_demand + safety_reserve
            surplus = max(0, avail_count - target_fleet) if hub["active"] else 0
            shortage = max(0, target_fleet - avail_count) if hub["active"] else 0
            dest_capacity = (
                int(hub["spaces_available_for_return"])
                if hub["active"] and hub["usable_capacity"] > 0
                else 0
            )

            if not hub["active"]:
                excluded_notes.append(
                    f"Hub {hid} ({hub['name']}) excluded from redistribution because status is Inactive (BR-OPS-03)."
                )
            elif shortage > 0 and dest_capacity == 0:
                excluded_notes.append(
                    f"Hub {hid} ({hub['name']}) has shortage={shortage} but 0 return slots available (BR-OPS-08)."
                )

            hub_gaps.append(
                {
                    "hub_id": hid,
                    "hub_name": hub["name"],
                    "zone": hub.get("zone", "CAMPUS_GENERAL"),
                    "active": hub["active"],
                    "usable_capacity": hub["usable_capacity"],
                    "occupied": hub["occupied"],
                    "reserved": hub["reserved"],
                    "destination_capacity": dest_capacity,
                    "current_utilization_pct": hub["effective_utilization_percent"],
                    "available_vehicles": avail_count,
                    "forecast_demand": forecast_demand,
                    "demand_source": demand_source,
                    "safety_reserve": safety_reserve,
                    "target_fleet": target_fleet,
                    "surplus": surplus,
                    "shortage": shortage,
                    "eligible_vehicles": eligible_list,
                    "excluded_vehicle_counts": excluded_counts,
                }
            )

        # Pairwise greedy allocation across surplus sources and shortage destinations
        sources = sorted(
            [g for g in hub_gaps if g["surplus"] > 0 and g["active"]],
            key=lambda g: (-g["surplus"], g["hub_id"]),
        )
        targets = sorted(
            [g for g in hub_gaps if g["shortage"] > 0 and g["active"]],
            key=lambda g: (-g["shortage"], -(g["current_utilization_pct"] or 0), g["hub_id"]),
        )

        rem_surplus = {s["hub_id"]: s["surplus"] for s in sources}
        rem_vehicles = {s["hub_id"]: list(s["eligible_vehicles"]) for s in sources}
        rem_shortage = {t["hub_id"]: t["shortage"] for t in targets}
        rem_dest_cap = {t["hub_id"]: t["destination_capacity"] for t in targets}

        recommendations: list[dict[str, Any]] = []
        for target in targets:
            tid = target["hub_id"]
            if rem_dest_cap[tid] <= 0:
                continue
            for source in sources:
                sid = source["hub_id"]
                if sid == tid or rem_surplus[sid] <= 0 or rem_shortage[tid] <= 0 or rem_dest_cap[tid] <= 0:
                    continue

                # Exact Spec Section 6.2 formula:
                # TransferQuantity = min(SurplusSource, ShortageTarget, DestinationCapacity, DispatchCapacity)
                qty = min(
                    rem_surplus[sid],
                    rem_shortage[tid],
                    rem_dest_cap[tid],
                    dispatch_cap,
                    len(rem_vehicles[sid]),
                )
                if qty <= 0:
                    continue

                chosen_vehicles = rem_vehicles[sid][:qty]
                rem_vehicles[sid] = rem_vehicles[sid][qty:]
                rem_surplus[sid] -= qty
                shortage_before = rem_shortage[tid]
                rem_shortage[tid] -= qty
                rem_dest_cap[tid] -= qty

                usable = target["usable_capacity"]
                incoming_total = (target["destination_capacity"] - rem_dest_cap[tid])
                projected_util = (
                    round((target["occupied"] + target["reserved"] + incoming_total) / usable * 100, 1)
                    if usable > 0
                    else None
                )
                duration_min = int(
                    travel_map.get(f"{sid}->{tid}", settings.default_transfer_minutes)
                )
                remaining_after_at_source = len(rem_vehicles[sid]) + source["target_fleet"]

                checks = [
                    {
                        "code": "SOURCE_SNAPSHOT_FRESH",
                        "passed": p1_fresh,
                        "detail": (
                            "P1 snapshot is fresh and eligible for plan approval."
                            if p1_fresh
                            else "P1 snapshot is STALE; refresh required before approval (BR-OPS-12)."
                        ),
                    },
                    {
                        "code": "VEHICLE_ELIGIBILITY_BR_OPS_06",
                        "passed": all(
                            v["status"] == "Available" and v["battery_percent"] > 25
                            for v in chosen_vehicles
                        ),
                        "detail": (
                            f"Selected {qty} Available vehicles with battery > 25% "
                            f"(excluded {source['excluded_vehicle_counts']['low_battery']} low-battery "
                            f"and {source['excluded_vehicle_counts']['not_available']} non-Available at source)."
                        ),
                    },
                    {
                        "code": "SOURCE_RESERVE_BR_OPS_07",
                        "passed": (source["available_vehicles"] - (source["surplus"] - rem_surplus[sid]))
                        >= source["target_fleet"],
                        "detail": (
                            f"Source {source['hub_name']} retains ≥ TargetFleet={source['target_fleet']} "
                            f"(forecast={source['forecast_demand']} + safety_reserve={source['safety_reserve']})."
                        ),
                    },
                    {
                        "code": "DESTINATION_ACTIVE_BR_OPS_03",
                        "passed": bool(target["active"] and target["usable_capacity"] > 0),
                        "detail": f"Destination {target['hub_name']} is Active with usable_capacity={usable}.",
                    },
                    {
                        "code": "DESTINATION_CAPACITY_BR_OPS_08",
                        "passed": qty <= target["destination_capacity"]
                        and (projected_util is not None and projected_util <= 100.0),
                        "detail": (
                            f"Transfer qty={qty} fits within available return slots "
                            f"({target['destination_capacity']}); projected utilization={projected_util}%."
                        ),
                    },
                    {
                        "code": "DISPATCH_CAPACITY_LIMIT",
                        "passed": qty <= dispatch_cap,
                        "detail": f"Transfer qty={qty} is within dispatch batch capacity ({dispatch_cap}).",
                    },
                ]

                rationale = (
                    f"{source['hub_name']} has {source['available_vehicles']} eligible vehicles vs "
                    f"TargetFleet {source['target_fleet']} (Surplus={source['surplus']}), while "
                    f"{target['hub_name']} has {target['available_vehicles']} eligible vehicles vs "
                    f"TargetFleet {target['target_fleet']} (Shortage={target['shortage']}, "
                    f"ReturnSlots={target['destination_capacity']}). Moving {qty} vehicle(s) "
                    f"({', '.join(v['id'] for v in chosen_vehicles)}) reduces shortage by {qty} "
                    f"in ~{duration_min} min (estimated)."
                )

                recommendations.append(
                    {
                        "candidate_id": f"REC-CAND-{len(recommendations) + 1:02d}",
                        "source_hub_id": sid,
                        "source_hub_name": source["hub_name"],
                        "target_hub_id": tid,
                        "target_hub_name": target["hub_name"],
                        "recommended_quantity": qty,
                        "eligible_vehicles": [
                            {
                                "id": v["id"],
                                "type": v["type"],
                                "battery_percent": v["battery_percent"],
                            }
                            for v in chosen_vehicles
                        ],
                        "excluded_at_source": source["excluded_vehicle_counts"],
                        "estimated_duration_minutes": duration_min,
                        "duration_is_estimated": True,
                        "current_target_utilization_pct": target["current_utilization_pct"],
                        "projected_target_utilization_pct": projected_util,
                        "shortage_before": shortage_before,
                        "expected_shortage_reduction": qty,
                        "shortage_after": shortage_before - qty,
                        "remaining_source_vehicles": remaining_after_at_source,
                        "can_approve_snapshot": p1_fresh,
                        "constraint_checks": checks,
                        "rationale": rationale,
                    }
                )

        recommendations.sort(
            key=lambda r: (
                -r["expected_shortage_reduction"],
                r["estimated_duration_minutes"],
                -r["recommended_quantity"],
            )
        )

        db.commit()
        return {
            "generated_at": utc_iso(),
            "horizon_minutes": req.horizon_minutes,
            "snapshot": SnapshotService.serialize_snapshot_meta(snapshot),
            "snapshot_fresh_for_approval": p1_fresh,
            "hub_imbalance_report": [
                {k: v for k, v in g.items() if k != "eligible_vehicles"} for g in hub_gaps
            ],
            "recommendations": recommendations,
            "diagnostics": excluded_notes,
        }

    def _validate_and_select_vehicles(
        self,
        db: Session,
        snapshot: OperationalSnapshotORM,
        source_hub_id: str,
        target_hub_id: str,
        quantity: int,
        requested_vehicle_ids: Optional[list[str]],
        strict_for_submission: bool,
        exclude_plan_id: Optional[str] = None,
    ) -> dict[str, Any]:
        if source_hub_id == target_hub_id:
            raise HTTPException(
                status_code=422, detail="source_hub_id and target_hub_id must be different."
            )

        p1_data = snapshot.payload["p1"]
        p2_data = snapshot.payload.get("p2") or {}
        hubs_by_id = {h["id"]: h for h in p1_data.get("hubs", [])}
        source_hub = hubs_by_id.get(source_hub_id)
        target_hub = hubs_by_id.get(target_hub_id)
        if source_hub is None:
            raise HTTPException(status_code=404, detail=f"Source hub '{source_hub_id}' not found.")
        if target_hub is None:
            raise HTTPException(status_code=404, detail=f"Target hub '{target_hub_id}' not found.")

        allocated_ids = self._active_allocated_vehicle_ids(db, exclude_plan_id=exclude_plan_id)
        source_vehicles = [
            v for v in p1_data.get("vehicles", []) if v["hub_id"] == source_hub_id
        ]
        vehicles_by_id = {v["id"]: v for v in source_vehicles}

        eligible_pool = [
            v for v in source_vehicles if self._is_vehicle_eligible(v, allocated_ids)[0]
        ]
        eligible_pool.sort(key=lambda v: (-v["battery_percent"], v["id"]))

        if requested_vehicle_ids:
            if len(requested_vehicle_ids) != quantity:
                raise HTTPException(
                    status_code=422,
                    detail="Length of vehicle_ids must match quantity.",
                )
            chosen: list[dict[str, Any]] = []
            for vid in requested_vehicle_ids:
                veh = vehicles_by_id.get(vid)
                if veh is None:
                    raise HTTPException(
                        status_code=422,
                        detail=f"Vehicle '{vid}' is not located at source hub '{source_hub_id}'.",
                    )
                ok, reason_key = self._is_vehicle_eligible(veh, allocated_ids)
                if not ok:
                    raise HTTPException(
                        status_code=422,
                        detail=f"Vehicle '{vid}' is ineligible for redistribution ({reason_key}).",
                    )
                chosen.append(veh)
        else:
            chosen = eligible_pool[:quantity]

        dem_map = p2_data.get("hub_demand", {})
        src_dem = dem_map.get(source_hub_id, {})
        tgt_dem = dem_map.get(target_hub_id, {})
        safety_reserve = int(src_dem.get("safety_reserve", settings.default_safety_reserve))
        tgt_shortage = max(
            0,
            int(tgt_dem.get("forecast_demand", 0))
            + int(tgt_dem.get("safety_reserve", settings.default_safety_reserve))
            - sum(
                self._is_vehicle_eligible(v, allocated_ids)[0]
                for v in p1_data.get("vehicles", [])
                if v["hub_id"] == target_hub_id
            ),
        )

        dest_active = bool(target_hub["active"] and target_hub["usable_capacity"] > 0)
        dest_slots = int(target_hub["spaces_available_for_return"]) if dest_active else 0
        enough_vehicles = len(chosen) == quantity
        reserve_ok = (len(eligible_pool) - quantity) >= safety_reserve
        dest_cap_ok = dest_active and quantity <= dest_slots
        fresh_ok = SnapshotService.is_snapshot_fresh(snapshot)

        usable = target_hub["usable_capacity"]
        projected_util = (
            round((target_hub["occupied"] + target_hub["reserved"] + quantity) / usable * 100, 1)
            if usable > 0
            else None
        )
        duration_min = int(
            p2_data.get("travel_minutes", {}).get(
                f"{source_hub_id}->{target_hub_id}", settings.default_transfer_minutes
            )
        )

        checks = [
            {
                "code": "SOURCE_SNAPSHOT_FRESH",
                "passed": fresh_ok,
                "detail": "Snapshot within freshness threshold."
                if fresh_ok
                else "Snapshot is stale; refresh required before approval (BR-OPS-12).",
            },
            {
                "code": "VEHICLE_ELIGIBILITY_BR_OPS_06",
                "passed": enough_vehicles,
                "detail": f"Found {len(chosen)}/{quantity} eligible Available vehicles with battery > 25%.",
            },
            {
                "code": "SOURCE_RESERVE_BR_OPS_07",
                "passed": reserve_ok,
                "detail": (
                    f"Source retains {len(eligible_pool) - quantity} eligible vehicles "
                    f"(min safety reserve = {safety_reserve})."
                ),
            },
            {
                "code": "DESTINATION_ACTIVE_BR_OPS_03",
                "passed": dest_active,
                "detail": (
                    f"Target hub {target_hub['name']} active={target_hub['active']}, "
                    f"usable_capacity={usable}."
                ),
            },
            {
                "code": "DESTINATION_CAPACITY_BR_OPS_08",
                "passed": dest_cap_ok,
                "detail": f"Requested quantity={quantity}, destination available return slots={dest_slots}.",
            },
        ]

        hard_passed = enough_vehicles and reserve_ok and dest_cap_ok and dest_active
        if strict_for_submission and not hard_passed:
            failed = [c["detail"] for c in checks if not c["passed"] and c["code"] != "SOURCE_SNAPSHOT_FRESH"]
            raise HTTPException(
                status_code=409,
                detail=f"Plan violates operational constraints: {'; '.join(failed)}",
            )

        return {
            "chosen_vehicles": chosen,
            "checks": checks,
            "hard_passed": hard_passed,
            "fresh_ok": fresh_ok,
            "projected_util": projected_util,
            "duration_min": duration_min,
            "expected_shortage_reduction": min(tgt_shortage, quantity) if tgt_shortage > 0 else quantity,
            "source_hub": source_hub,
            "target_hub": target_hub,
        }

    def create_plan(
        self,
        db: Session,
        req: RedistributionPlanCreateRequest,
        actor: ActorContext,
        source_run_id: Optional[str] = None,
        source_recommendation_id: Optional[str] = None,
    ) -> dict[str, Any]:
        snapshot: Optional[OperationalSnapshotORM] = None
        if req.snapshot_id:
            snapshot = db.get(OperationalSnapshotORM, req.snapshot_id)
        if snapshot is None:
            snapshot = self.snapshot_service.capture_snapshot(
                db=db, horizon_minutes=req.horizon_minutes, require_p1=True
            )

        val = self._validate_and_select_vehicles(
            db=db,
            snapshot=snapshot,
            source_hub_id=req.source_hub_id,
            target_hub_id=req.target_hub_id,
            quantity=req.quantity,
            requested_vehicle_ids=req.vehicle_ids,
            strict_for_submission=req.submit_immediately,
        )

        initial_status = PlanStatus.PROPOSED if req.submit_immediately else PlanStatus.DRAFT
        now = utc_now()
        rationale = (
            req.reason
            or f"Redistribute {req.quantity} vehicle(s) from {val['source_hub']['name']} to {val['target_hub']['name']}."
        )

        plan = RedistributionPlanORM(
            plan_id=_next_plan_id(db),
            name=req.name,
            status=initial_status.value,
            horizon_minutes=req.horizon_minutes,
            snapshot_id=snapshot.snapshot_id,
            source_hub_id=req.source_hub_id,
            target_hub_id=req.target_hub_id,
            recommended_quantity=req.quantity,
            estimated_duration_minutes=val["duration_min"],
            projected_utilization_pct=val["projected_util"],
            expected_shortage_reduction=val["expected_shortage_reduction"],
            rationale=rationale,
            constraint_checks=val["checks"],
            reason=req.reason,
            sync_status=SyncStatus.NOT_APPLICABLE.value,
            source_run_id=source_run_id,
            source_recommendation_id=source_recommendation_id,
            created_by=actor.actor_id,
            updated_by=actor.actor_id,
            created_at=now,
            updated_at=now,
            version=1,
        )
        db.add(plan)
        db.flush()

        for veh in val["chosen_vehicles"]:
            db.add(
                TransferItemORM(
                    item_id=_new_item_id(),
                    plan_id=plan.plan_id,
                    vehicle_id=veh["id"],
                    vehicle_type=veh["type"],
                    battery_percent=veh["battery_percent"],
                    source_hub_id=req.source_hub_id,
                    target_hub_id=req.target_hub_id,
                    status=TransferItemStatus.PENDING.value,
                    p1_sync_status=SyncStatus.NOT_STARTED.value,
                )
            )

        if initial_status == PlanStatus.PROPOSED:
            create_notification(
                db=db,
                severity="MEDIUM",
                category="PLAN_PROPOSED",
                title=f"Plan Awaiting Approval: {plan.plan_id}",
                message=f"{plan.name} ({req.quantity} vehicles: {req.source_hub_id} -> {req.target_hub_id})",
                entity_type="REDISTRIBUTION_PLAN",
                entity_id=plan.plan_id,
            )

        record_audit(
            db=db,
            actor=actor,
            action="PLAN_CREATED",
            entity_type="REDISTRIBUTION_PLAN",
            entity_id=plan.plan_id,
            old_value=None,
            new_value={
                "status": plan.status,
                "source_hub_id": plan.source_hub_id,
                "target_hub_id": plan.target_hub_id,
                "quantity": plan.recommended_quantity,
                "source_run_id": source_run_id,
            },
            reason=rationale,
        )
        db.commit()
        db.refresh(plan)
        return serialize_plan(plan)

    def edit_plan(
        self,
        db: Session,
        plan_id: str,
        req: RedistributionPlanEditRequest,
        actor: ActorContext,
    ) -> dict[str, Any]:
        plan = db.get(RedistributionPlanORM, plan_id)
        if plan is None:
            raise HTTPException(status_code=404, detail=f"Plan '{plan_id}' not found.")

        cur_status = PlanStatus(plan.status)
        if cur_status in {PlanStatus.IN_PROGRESS, PlanStatus.COMPLETED, PlanStatus.CANCELLED}:
            raise HTTPException(
                status_code=409,
                detail=f"Cannot edit a plan in '{cur_status.value}' status.",
            )

        old_val = {
            "status": plan.status,
            "source_hub_id": plan.source_hub_id,
            "target_hub_id": plan.target_hub_id,
            "quantity": plan.recommended_quantity,
            "version": plan.version,
        }

        new_source = req.source_hub_id or plan.source_hub_id
        new_target = req.target_hub_id or plan.target_hub_id
        new_qty = req.quantity or plan.recommended_quantity

        snapshot = self.snapshot_service.capture_snapshot(
            db=db, horizon_minutes=plan.horizon_minutes, require_p1=True
        )
        val = self._validate_and_select_vehicles(
            db=db,
            snapshot=snapshot,
            source_hub_id=new_source,
            target_hub_id=new_target,
            quantity=new_qty,
            requested_vehicle_ids=req.vehicle_ids,
            strict_for_submission=False,
            exclude_plan_id=plan.plan_id,
        )

        # BR-OPS-09: Any edit after APPROVED resets status to PROPOSED for re-approval;
        # editing PROPOSED returns to DRAFT unless all constraints pass cleanly.
        if cur_status == PlanStatus.APPROVED:
            plan.status = PlanStatus.PROPOSED.value
            plan.approved_by = None
            plan.approved_at = None
        elif cur_status == PlanStatus.PROPOSED and not val["hard_passed"]:
            plan.status = PlanStatus.DRAFT.value

        if req.name:
            plan.name = req.name
        plan.source_hub_id = new_source
        plan.target_hub_id = new_target
        plan.recommended_quantity = new_qty
        plan.snapshot_id = snapshot.snapshot_id
        plan.estimated_duration_minutes = val["duration_min"]
        plan.projected_utilization_pct = val["projected_util"]
        plan.expected_shortage_reduction = val["expected_shortage_reduction"]
        plan.constraint_checks = val["checks"]
        plan.reason = req.reason
        plan.updated_by = actor.actor_id
        plan.updated_at = utc_now()
        plan.version += 1

        # Rebuild transfer items
        plan.items.clear()
        db.flush()
        for veh in val["chosen_vehicles"]:
            plan.items.append(
                TransferItemORM(
                    item_id=_new_item_id(),
                    plan_id=plan.plan_id,
                    vehicle_id=veh["id"],
                    vehicle_type=veh["type"],
                    battery_percent=veh["battery_percent"],
                    source_hub_id=new_source,
                    target_hub_id=new_target,
                    status=TransferItemStatus.PENDING.value,
                    p1_sync_status=SyncStatus.NOT_STARTED.value,
                )
            )

        record_audit(
            db=db,
            actor=actor,
            action="PLAN_EDITED",
            entity_type="REDISTRIBUTION_PLAN",
            entity_id=plan.plan_id,
            old_value=old_val,
            new_value={
                "status": plan.status,
                "source_hub_id": plan.source_hub_id,
                "target_hub_id": plan.target_hub_id,
                "quantity": plan.recommended_quantity,
                "version": plan.version,
            },
            reason=req.reason,
        )
        db.commit()
        db.refresh(plan)
        return serialize_plan(plan)

    def transition_plan_status(
        self,
        db: Session,
        plan_id: str,
        req: RedistributionPlanStatusRequest,
        actor: ActorContext,
    ) -> dict[str, Any]:
        plan = db.get(RedistributionPlanORM, plan_id)
        if plan is None:
            raise HTTPException(status_code=404, detail=f"Plan '{plan_id}' not found.")

        cur = PlanStatus(plan.status)
        action = req.action.strip().lower()
        now = utc_now()
        old_val = {"status": plan.status, "sync_status": plan.sync_status, "version": plan.version}

        if action == "submit":
            if cur != PlanStatus.DRAFT:
                raise HTTPException(
                    status_code=409,
                    detail=f"Only a DRAFT plan can be submitted (current: {cur.value}).",
                )
            snapshot = self.snapshot_service.capture_snapshot(
                db=db, horizon_minutes=plan.horizon_minutes, require_p1=True
            )
            requested_vids = [it.vehicle_id for it in plan.items] or None
            val = self._validate_and_select_vehicles(
                db=db,
                snapshot=snapshot,
                source_hub_id=plan.source_hub_id,
                target_hub_id=plan.target_hub_id,
                quantity=plan.recommended_quantity,
                requested_vehicle_ids=requested_vids if requested_vids and len(requested_vids) == plan.recommended_quantity else None,
                strict_for_submission=True,
                exclude_plan_id=plan.plan_id,
            )
            plan.snapshot_id = snapshot.snapshot_id
            plan.constraint_checks = val["checks"]
            plan.status = PlanStatus.PROPOSED.value
            if not plan.items:
                for veh in val["chosen_vehicles"]:
                    plan.items.append(
                        TransferItemORM(
                            item_id=_new_item_id(),
                            plan_id=plan.plan_id,
                            vehicle_id=veh["id"],
                            vehicle_type=veh["type"],
                            battery_percent=veh["battery_percent"],
                            source_hub_id=plan.source_hub_id,
                            target_hub_id=plan.target_hub_id,
                            status=TransferItemStatus.PENDING.value,
                            p1_sync_status=SyncStatus.NOT_STARTED.value,
                        )
                    )
            create_notification(
                db=db,
                severity="MEDIUM",
                category="PLAN_PROPOSED",
                title=f"Plan Submitted for Approval: {plan.plan_id}",
                message=plan.name,
                entity_type="REDISTRIBUTION_PLAN",
                entity_id=plan.plan_id,
            )

        elif action == "request_changes":
            if cur != PlanStatus.PROPOSED:
                raise HTTPException(status_code=409, detail="Only PROPOSED plans can be returned to DRAFT.")
            if not (req.reason and req.reason.strip()):
                raise HTTPException(status_code=422, detail="Reason comment is required when requesting changes.")
            plan.status = PlanStatus.DRAFT.value
            plan.rejection_or_cancel_reason = req.reason.strip()

        elif action == "approve":
            if not actor.has_permission("redistribution:approve"):
                raise HTTPException(
                    status_code=403,
                    detail="Permission 'redistribution:approve' (Operations Supervisor) is required to approve plans (TC-OPS-14).",
                )
            if cur != PlanStatus.PROPOSED:
                raise HTTPException(
                    status_code=409,
                    detail=f"Only a PROPOSED plan can be approved (current: {cur.value}).",
                )
            snapshot_obj = db.get(OperationalSnapshotORM, plan.snapshot_id) if plan.snapshot_id else None
            if snapshot_obj is None or not SnapshotService.is_snapshot_fresh(snapshot_obj):
                raise HTTPException(
                    status_code=409,
                    detail="Cannot approve plan: operational snapshot is STALE or expired. Re-validate with a fresh snapshot first (BR-OPS-12 / TC-OPS-13).",
                )
            # Re-verify live P1 freshness & constraints before approving
            live_p1 = self.p1_adapter.read_operational_state()
            if live_p1.freshness.status in {SourceStatus.STALE, SourceStatus.UNAVAILABLE}:
                raise HTTPException(
                    status_code=409,
                    detail="Cannot approve plan while live P1 source is STALE or UNAVAILABLE (BR-OPS-12).",
                )
            live_snap = self.snapshot_service.capture_snapshot(
                db=db, horizon_minutes=plan.horizon_minutes, require_p1=True
            )
            self._validate_and_select_vehicles(
                db=db,
                snapshot=live_snap,
                source_hub_id=plan.source_hub_id,
                target_hub_id=plan.target_hub_id,
                quantity=plan.recommended_quantity,
                requested_vehicle_ids=[it.vehicle_id for it in plan.items],
                strict_for_submission=True,
                exclude_plan_id=plan.plan_id,
            )
            plan.status = PlanStatus.APPROVED.value
            plan.approved_by = actor.actor_id
            plan.approved_at = now
            plan.sync_status = SyncStatus.NOT_STARTED.value
            if req.reason:
                plan.reason = req.reason.strip()

        elif action == "reject":
            if not actor.has_permission("redistribution:approve"):
                raise HTTPException(
                    status_code=403,
                    detail="Permission 'redistribution:approve' is required to reject a proposed plan.",
                )
            if cur != PlanStatus.PROPOSED:
                raise HTTPException(status_code=409, detail="Only a PROPOSED plan can be rejected.")
            if not (req.reason and req.reason.strip()):
                raise HTTPException(status_code=422, detail="Rejection reason is required.")
            plan.status = PlanStatus.CANCELLED.value
            plan.rejection_or_cancel_reason = req.reason.strip()
            for item in plan.items:
                item.status = TransferItemStatus.CANCELLED.value

        elif action == "dispatch":
            if cur != PlanStatus.APPROVED:
                raise HTTPException(
                    status_code=409,
                    detail=f"Plan must be APPROVED before dispatch (BR-OPS-09; current: {cur.value}).",
                )
            lead = (req.dispatch_lead or actor.actor_name).strip()
            plan.status = PlanStatus.IN_PROGRESS.value
            plan.dispatch_lead = lead
            plan.sync_status = SyncStatus.PENDING.value
            for item in plan.items:
                if item.status == TransferItemStatus.PENDING.value:
                    item.status = TransferItemStatus.DISPATCHED.value
                    item.assigned_to = lead
                    item.planned_departure = now
                    item.actual_departure = now

        elif action == "cancel":
            if cur in {PlanStatus.COMPLETED, PlanStatus.CANCELLED}:
                raise HTTPException(status_code=409, detail=f"Cannot cancel a {cur.value} plan.")
            if not (req.reason and req.reason.strip()):
                raise HTTPException(status_code=422, detail="Cancellation reason is required (BR-OPS-13).")
            plan.status = PlanStatus.CANCELLED.value
            plan.rejection_or_cancel_reason = req.reason.strip()
            for item in plan.items:
                if item.status not in {TransferItemStatus.ARRIVED.value, TransferItemStatus.BLOCKED.value}:
                    item.status = TransferItemStatus.CANCELLED.value

        elif action == "complete":
            if cur != PlanStatus.IN_PROGRESS:
                raise HTTPException(status_code=409, detail="Only an IN_PROGRESS plan can be completed.")
            self._evaluate_plan_completion(plan, strict_raise=True)

        else:
            raise HTTPException(status_code=422, detail=f"Unsupported plan action '{req.action}'.")

        plan.updated_by = actor.actor_id
        plan.updated_at = now
        plan.version += 1

        record_audit(
            db=db,
            actor=actor,
            action=f"PLAN_{action.upper()}",
            entity_type="REDISTRIBUTION_PLAN",
            entity_id=plan.plan_id,
            old_value=old_val,
            new_value={
                "status": plan.status,
                "sync_status": plan.sync_status,
                "dispatch_lead": plan.dispatch_lead,
                "version": plan.version,
            },
            reason=req.reason or f"Plan action '{action}' executed.",
        )
        db.commit()
        db.refresh(plan)
        return serialize_plan(plan)

    def update_transfer_item(
        self,
        db: Session,
        plan_id: str,
        item_id: str,
        req: TransferItemUpdateRequest,
        actor: ActorContext,
    ) -> dict[str, Any]:
        plan = db.get(RedistributionPlanORM, plan_id)
        if plan is None:
            raise HTTPException(status_code=404, detail=f"Plan '{plan_id}' not found.")
        if PlanStatus(plan.status) not in {PlanStatus.APPROVED, PlanStatus.IN_PROGRESS}:
            raise HTTPException(
                status_code=409,
                detail=f"Cannot update transfer items while plan status is '{plan.status}'.",
            )

        item = next((i for i in plan.items if i.item_id == item_id), None)
        if item is None:
            raise HTTPException(status_code=404, detail=f"Transfer item '{item_id}' not found in plan.")

        now = utc_now()
        old_item_state = {"status": item.status, "p1_sync_status": item.p1_sync_status}

        if req.status == TransferItemStatus.BLOCKED and not (
            req.exception_reason and req.exception_reason.strip()
        ):
            raise HTTPException(
                status_code=422, detail="exception_reason is required when marking a TransferItem BLOCKED."
            )

        if PlanStatus(plan.status) == PlanStatus.APPROVED and req.status in {
            TransferItemStatus.DISPATCHED,
            TransferItemStatus.IN_PROGRESS,
            TransferItemStatus.ARRIVED,
        }:
            plan.status = PlanStatus.IN_PROGRESS.value
            plan.dispatch_lead = plan.dispatch_lead or req.assigned_to or actor.actor_name

        item.status = req.status.value
        if req.assigned_to:
            item.assigned_to = req.assigned_to.strip()
        if req.note:
            item.note = req.note.strip()
        if req.exception_reason:
            item.exception_reason = req.exception_reason.strip()

        if req.status in {TransferItemStatus.DISPATCHED, TransferItemStatus.IN_PROGRESS}:
            if item.actual_departure is None:
                item.actual_departure = now

        if req.status == TransferItemStatus.ARRIVED:
            if item.actual_departure is None:
                item.actual_departure = now
            item.actual_arrival = now
            sync_res = self.p1_adapter.verify_vehicle_transfer_sync(
                vehicle_id=item.vehicle_id,
                source_hub_id=item.source_hub_id,
                target_hub_id=item.target_hub_id,
            )
            item.p1_sync_status = sync_res["sync_status"]
            item.note = (
                f"{item.note} | {sync_res['detail']}" if item.note else sync_res["detail"]
            )

        self._evaluate_plan_completion(plan, strict_raise=False)
        plan.updated_by = actor.actor_id
        plan.updated_at = now

        record_audit(
            db=db,
            actor=actor,
            action="TRANSFER_ITEM_UPDATED",
            entity_type="TRANSFER_ITEM",
            entity_id=item.item_id,
            old_value=old_item_state,
            new_value={
                "status": item.status,
                "p1_sync_status": item.p1_sync_status,
                "plan_status": plan.status,
                "plan_sync_status": plan.sync_status,
            },
            reason=req.exception_reason or req.note or f"TransferItem -> {item.status}",
        )
        db.commit()
        db.refresh(plan)
        return serialize_plan(plan)

    def _evaluate_plan_completion(
        self, plan: RedistributionPlanORM, strict_raise: bool = False
    ) -> None:
        """Re-check P1 sync across all items; never mark COMPLETED unless P1 confirms sync!"""
        active_items = [
            i for i in plan.items if i.status != TransferItemStatus.CANCELLED.value
        ]
        if not active_items:
            if strict_raise:
                raise HTTPException(status_code=409, detail="Plan has no active transfer items.")
            return

        # Refresh sync status for arrived items
        for item in active_items:
            if item.status == TransferItemStatus.ARRIVED.value:
                sync_res = self.p1_adapter.verify_vehicle_transfer_sync(
                    vehicle_id=item.vehicle_id,
                    source_hub_id=item.source_hub_id,
                    target_hub_id=item.target_hub_id,
                )
                item.p1_sync_status = sync_res["sync_status"]

        if any(i.p1_sync_status == SyncStatus.CONFLICT.value for i in active_items):
            plan.sync_status = SyncStatus.CONFLICT.value
            if strict_raise:
                raise HTTPException(
                    status_code=409,
                    detail="P1 Sync Conflict detected on one or more vehicles; refresh and resolve before completing (UC-P4-04 8b).",
                )
            return

        if any(i.status == TransferItemStatus.BLOCKED.value for i in active_items):
            plan.sync_status = SyncStatus.PENDING.value
            if strict_raise:
                raise HTTPException(
                    status_code=409,
                    detail="Cannot complete plan while one or more transfer items are BLOCKED (TC-OPS-15).",
                )
            return

        all_arrived = all(i.status == TransferItemStatus.ARRIVED.value for i in active_items)
        if not all_arrived:
            plan.sync_status = SyncStatus.PENDING.value
            if strict_raise:
                raise HTTPException(
                    status_code=409,
                    detail="Cannot complete plan until all transfer items have ARRIVED.",
                )
            return

        all_synced = all(i.p1_sync_status == SyncStatus.SYNCED.value for i in active_items)
        if not all_synced:
            plan.sync_status = SyncStatus.PENDING.value
            if strict_raise:
                raise HTTPException(
                    status_code=409,
                    detail=(
                        "All vehicles arrived physically, but P1 hub-assignment confirmation is still "
                        "PENDING. Plan remains IN_PROGRESS and cannot be falsely marked COMPLETED."
                    ),
                )
            return

        plan.sync_status = SyncStatus.SYNCED.value
        plan.status = PlanStatus.COMPLETED.value
        plan.completed_at = utc_now()

    def list_plans(
        self, db: Session, status: Optional[str] = None
    ) -> list[dict[str, Any]]:
        stmt = select(RedistributionPlanORM).order_by(RedistributionPlanORM.created_at.desc())
        if status and status.upper() != "ALL":
            stmt = stmt.where(RedistributionPlanORM.status == status.upper())
        return [serialize_plan(p) for p in db.scalars(stmt).all()]

    def get_plan(self, db: Session, plan_id: str) -> dict[str, Any]:
        plan = db.get(RedistributionPlanORM, plan_id)
        if plan is None:
            raise HTTPException(status_code=404, detail=f"Plan '{plan_id}' not found.")
        return serialize_plan(plan)

