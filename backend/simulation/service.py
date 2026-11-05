"""UC-P4-05 & UC-P4-06: Simulation orchestration, decision persistence, export & plan draft handoff."""

from __future__ import annotations

import csv
import io
import time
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
from backend.operations.audit_service import record_audit
from backend.operations.orm_models import OperationalSnapshotORM
from backend.operations.redistribution_service import RedistributionService
from backend.operations.schemas import RedistributionPlanCreateRequest
from backend.operations.snapshot_service import SnapshotService
from backend.shared.auth import ActorContext
from backend.shared.contracts import P1MobilityPort, P2DemandPort, P3ChargingPort, utc_iso, utc_now
from backend.simulation.engine import SimulationEngine, get_scenario_templates
from backend.simulation.orm_models import (
    RecommendationType,
    SimulationDecisionORM,
    SimulationRecommendationORM,
    SimulationResultORM,
    SimulationRunORM,
    SimulationRunStatus,
    SimulationScenarioORM,
)
from backend.simulation.schemas import (
    CreatePlanFromRecommendationRequest,
    SimulationCancelRequest,
    SimulationCreateRequest,
    SimulationDecisionCreateRequest,
)


def _next_run_id(db: Session) -> str:
    count = len(db.scalars(select(SimulationRunORM.run_id)).all())
    return f"SIM-2026-{count + 1:04d}-{uuid.uuid4().hex[:4].upper()}"


class SimulationService:
    """Orchestrates What-if Simulation runs, enforcing strict snapshot isolation."""

    def __init__(
        self,
        p1_adapter: Optional[P1MobilityPort] = None,
        p2_adapter: Optional[P2DemandPort] = None,
        p3_adapter: Optional[P3ChargingPort] = None,
        engine: Optional[SimulationEngine] = None,
    ) -> None:
        self.p1_adapter = p1_adapter or P1MobilityAdapter()
        self.p2_adapter = p2_adapter or SeededP2ReservationAdapter()
        self.p3_adapter = p3_adapter or SeededP3ChargingAdapter()
        self.snapshot_service = SnapshotService(
            p1_adapter=self.p1_adapter,
            p2_adapter=self.p2_adapter,
            p3_adapter=self.p3_adapter,
        )
        self.redistribution_service = RedistributionService(
            p1_adapter=self.p1_adapter,
            p2_adapter=self.p2_adapter,
            p3_adapter=self.p3_adapter,
        )
        self.engine = engine or SimulationEngine()

    def list_templates(self) -> list[dict[str, Any]]:
        return [tpl.model_dump() for tpl in get_scenario_templates()]

    def create_and_run_simulation(
        self, db: Session, req: SimulationCreateRequest, actor: ActorContext
    ) -> dict[str, Any]:
        # 1. Capture or load immutable snapshot
        if req.snapshot_id:
            snapshot = db.get(OperationalSnapshotORM, req.snapshot_id)
            if snapshot is None:
                raise HTTPException(
                    status_code=404, detail=f"Snapshot '{req.snapshot_id}' not found."
                )
        else:
            snapshot = self.snapshot_service.capture_snapshot(
                db=db, horizon_minutes=req.horizon_minutes, require_p1=True
            )

        # Validate target_hub_ids against snapshot hubs
        known_hub_ids = {h["id"] for h in (snapshot.payload.get("p1") or {}).get("hubs", [])}
        unknown_hubs = [hid for hid in req.target_hub_ids if hid not in known_hub_ids]
        if unknown_hubs:
            raise HTTPException(
                status_code=422,
                detail=f"Unknown target_hub_ids: {', '.join(unknown_hubs)}.",
            )

        # 2. Record pre-run operational hashes to prove S_after == S_before
        pre_hashes = self.snapshot_service.compute_live_operational_hashes(
            horizon_minutes=req.horizon_minutes
        )

        # 3. Persist Scenario & Run (parameters frozen once QUEUED)
        scenario = SimulationScenarioORM(
            scenario_id=f"SCN-{uuid.uuid4().hex[:10].upper()}",
            name=req.name,
            scenario_type=req.scenario_type.value,
            description=req.description,
            target_hub_ids=req.target_hub_ids,
            parameters=req.parameters.model_dump(),
            start_offset_minutes=req.start_offset_minutes,
            duration_minutes=req.duration_minutes,
            horizon_minutes=req.horizon_minutes,
            step_minutes=req.step_minutes,
            is_template=False,
            created_by=actor.actor_id,
            created_at=utc_now(),
        )
        db.add(scenario)
        db.flush()

        run = SimulationRunORM(
            run_id=_next_run_id(db),
            scenario_id=scenario.scenario_id,
            snapshot_id=snapshot.snapshot_id,
            status=SimulationRunStatus.QUEUED.value,
            engine_version=self.engine.engine_version,
            scenario_snapshot_json=req.model_dump(),
            pre_run_source_hash=pre_hashes["COMBINED"],
            isolation_verified=False,
            created_by=actor.actor_id,
            created_at=utc_now(),
        )
        db.add(run)
        db.flush()

        if req.defer_execution:
            post_hashes = self.snapshot_service.compute_live_operational_hashes(
                horizon_minutes=req.horizon_minutes
            )
            run.post_run_source_hash = post_hashes["COMBINED"]
            run.isolation_verified = run.pre_run_source_hash == run.post_run_source_hash
            record_audit(
                db=db,
                actor=actor,
                action="SIMULATION_QUEUED",
                entity_type="SIMULATION_RUN",
                entity_id=run.run_id,
                old_value=None,
                new_value={"status": run.status, "snapshot_id": snapshot.snapshot_id},
                reason=req.name,
            )
            db.commit()
            db.refresh(run)
            return self.serialize_run(db, run)

        return self._execute_queued_run(db=db, run=run, snapshot=snapshot, req=req, actor=actor)

    def _execute_queued_run(
        self,
        db: Session,
        run: SimulationRunORM,
        snapshot: OperationalSnapshotORM,
        req: SimulationCreateRequest,
        actor: ActorContext,
    ) -> dict[str, Any]:
        run.status = SimulationRunStatus.RUNNING.value
        run.started_at = utc_now()
        t0 = time.perf_counter()

        try:
            sim_out = self.engine.execute(snapshot_payload=snapshot.payload, req=req)
            elapsed_ms = int((time.perf_counter() - t0) * 1000)

            post_hashes = self.snapshot_service.compute_live_operational_hashes(
                horizon_minutes=req.horizon_minutes
            )
            run.post_run_source_hash = post_hashes["COMBINED"]
            run.isolation_verified = run.pre_run_source_hash == run.post_run_source_hash
            run.status = SimulationRunStatus.COMPLETED.value
            run.completed_at = utc_now()
            run.execution_ms = elapsed_ms

            result_row = SimulationResultORM(
                result_id=f"RES-{uuid.uuid4().hex[:10].upper()}",
                run_id=run.run_id,
                baseline_kpis=sim_out["baseline_kpis"],
                scenario_kpis=sim_out["scenario_kpis"],
                deltas=sim_out["deltas"],
                hub_impacts=sim_out["hub_impacts"],
                timeline_series=sim_out["timeline_series"],
                execution_log=sim_out["execution_log"],
                generated_at=utc_now(),
            )
            db.add(result_row)
            db.flush()

            for idx, rec in enumerate(sim_out["recommendations"], start=1):
                db.add(
                    SimulationRecommendationORM(
                        recommendation_id=f"SREC-{run.run_id.split('-')[-1]}-{idx:02d}-{uuid.uuid4().hex[:4].upper()}",
                        result_id=result_row.result_id,
                        run_id=run.run_id,
                        recommendation_type=rec["recommendation_type"],
                        priority=rec["priority"],
                        priority_label=rec["priority_label"],
                        title=rec["title"],
                        rationale=rec["rationale"],
                        input_metrics=rec["input_metrics"],
                        constraint_checks=rec["constraint_checks"],
                        expected_impact=rec["expected_impact"],
                        action_payload=rec["action_payload"],
                        status="PROPOSED",
                    )
                )

            record_audit(
                db=db,
                actor=actor,
                action="SIMULATION_COMPLETED",
                entity_type="SIMULATION_RUN",
                entity_id=run.run_id,
                old_value={"status": "RUNNING"},
                new_value={
                    "status": run.status,
                    "snapshot_id": snapshot.snapshot_id,
                    "isolation_verified": run.isolation_verified,
                    "execution_ms": elapsed_ms,
                },
                reason=req.name,
            )
            db.commit()
            db.refresh(run)
            return self.serialize_run(db, run)

        except Exception as exc:
            elapsed_ms = int((time.perf_counter() - t0) * 1000)
            post_hashes = self.snapshot_service.compute_live_operational_hashes(
                horizon_minutes=req.horizon_minutes
            )
            run.post_run_source_hash = post_hashes["COMBINED"]
            run.isolation_verified = run.pre_run_source_hash == run.post_run_source_hash
            run.status = SimulationRunStatus.FAILED.value
            run.completed_at = utc_now()
            run.execution_ms = elapsed_ms
            run.error_summary = str(exc)

            record_audit(
                db=db,
                actor=actor,
                action="SIMULATION_FAILED",
                entity_type="SIMULATION_RUN",
                entity_id=run.run_id,
                old_value={"status": "RUNNING"},
                new_value={
                    "status": run.status,
                    "error_summary": run.error_summary,
                    "isolation_verified": run.isolation_verified,
                },
                reason=str(exc),
            )
            db.commit()
            db.refresh(run)
            return self.serialize_run(db, run)

    def cancel_run(
        self,
        db: Session,
        run_id: str,
        req: SimulationCancelRequest,
        actor: ActorContext,
    ) -> dict[str, Any]:
        run = db.get(SimulationRunORM, run_id)
        if run is None:
            raise HTTPException(status_code=404, detail=f"Simulation run '{run_id}' not found.")
        if SimulationRunStatus(run.status) not in {
            SimulationRunStatus.QUEUED,
            SimulationRunStatus.RUNNING,
        }:
            raise HTTPException(
                status_code=409,
                detail=f"Cannot cancel simulation run in '{run.status}' state (NFR-SIM-05).",
            )

        old_status = run.status
        run.status = SimulationRunStatus.CANCELLED.value
        run.cancel_reason = req.reason.strip()
        run.completed_at = utc_now()
        post_hashes = self.snapshot_service.compute_live_operational_hashes()
        run.post_run_source_hash = post_hashes["COMBINED"]
        run.isolation_verified = run.pre_run_source_hash == run.post_run_source_hash

        record_audit(
            db=db,
            actor=actor,
            action="SIMULATION_CANCELLED",
            entity_type="SIMULATION_RUN",
            entity_id=run.run_id,
            old_value={"status": old_status},
            new_value={"status": run.status, "isolation_verified": run.isolation_verified},
            reason=run.cancel_reason,
        )
        db.commit()
        db.refresh(run)
        return self.serialize_run(db, run)

    def list_runs(self, db: Session, limit: int = 50) -> list[dict[str, Any]]:
        stmt = (
            select(SimulationRunORM)
            .order_by(SimulationRunORM.created_at.desc())
            .limit(max(1, min(limit, 200)))
        )
        return [self.serialize_run(db, r) for r in db.scalars(stmt).all()]

    def get_run(self, db: Session, run_id: str) -> dict[str, Any]:
        run = db.get(SimulationRunORM, run_id)
        if run is None:
            raise HTTPException(status_code=404, detail=f"Simulation run '{run_id}' not found.")
        return self.serialize_run(db, run)

    def get_run_results(self, db: Session, run_id: str) -> dict[str, Any]:
        run = db.get(SimulationRunORM, run_id)
        if run is None:
            raise HTTPException(status_code=404, detail=f"Simulation run '{run_id}' not found.")
        if run.status != SimulationRunStatus.COMPLETED.value or run.result is None:
            raise HTTPException(
                status_code=409,
                detail=f"Simulation run '{run_id}' is in '{run.status}' status; final KPI results are only available when COMPLETED (UC-P4-06 1a).",
            )

        snapshot = db.get(OperationalSnapshotORM, run.snapshot_id)
        live_hashes = self.snapshot_service.compute_live_operational_hashes()
        state_diverged = live_hashes["P1"] != (snapshot.source_hashes.get("P1") if snapshot else "")

        return {
            "run": self.serialize_run(db, run),
            "snapshot": SnapshotService.serialize_snapshot_meta(snapshot) if snapshot else None,
            "operational_state_diverged_since_snapshot": state_diverged,
            "revalidation_notice": (
                "Historical / Revalidate before approval: live P1 state has changed since this simulation snapshot."
                if state_diverged
                else "Snapshot matches current live P1 inventory."
            ),
            "baseline_kpis": run.result.baseline_kpis,
            "scenario_kpis": run.result.scenario_kpis,
            "deltas": run.result.deltas,
            "hub_impacts": run.result.hub_impacts,
            "timeline_series": run.result.timeline_series,
            "execution_log": run.result.execution_log,
            "recommendations": [
                {
                    "recommendation_id": r.recommendation_id,
                    "recommendation_type": r.recommendation_type,
                    "priority": r.priority,
                    "priority_label": r.priority_label,
                    "title": r.title,
                    "rationale": r.rationale,
                    "input_metrics": r.input_metrics,
                    "constraint_checks": r.constraint_checks,
                    "expected_impact": r.expected_impact,
                    "action_payload": r.action_payload,
                    "linked_plan_id": r.linked_plan_id,
                    "status": r.status,
                    "requires_live_revalidation": state_diverged,
                }
                for r in run.recommendations
            ],
            "decisions": [
                {
                    "decision_id": d.decision_id,
                    "decision_type": d.decision_type,
                    "decision_note": d.decision_note,
                    "selected_recommendation_id": d.selected_recommendation_id,
                    "actor_id": d.actor_id,
                    "actor_name": d.actor_name,
                    "created_at": utc_iso(d.created_at),
                }
                for d in run.decisions
            ],
        }

    def save_decision(
        self,
        db: Session,
        run_id: str,
        req: SimulationDecisionCreateRequest,
        actor: ActorContext,
    ) -> dict[str, Any]:
        run = db.get(SimulationRunORM, run_id)
        if run is None:
            raise HTTPException(status_code=404, detail=f"Simulation run '{run_id}' not found.")
        if run.status != SimulationRunStatus.COMPLETED.value:
            raise HTTPException(
                status_code=409,
                detail="Decisions can only be saved on COMPLETED simulation runs.",
            )

        note = req.decision_note.strip()
        if not note:
            raise HTTPException(status_code=422, detail="decision_note is required (UC-P4-06 5a).")

        if req.selected_recommendation_id:
            rec = next(
                (r for r in run.recommendations if r.recommendation_id == req.selected_recommendation_id),
                None,
            )
            if rec is None:
                raise HTTPException(
                    status_code=404,
                    detail=f"Recommendation '{req.selected_recommendation_id}' not found in run.",
                )
            rec.status = "DECISION_RECORDED"

        decision = SimulationDecisionORM(
            decision_id=f"DEC-{uuid.uuid4().hex[:10].upper()}",
            run_id=run.run_id,
            decision_type=req.decision_type.strip().upper(),
            decision_note=note,
            selected_recommendation_id=req.selected_recommendation_id,
            actor_id=actor.actor_id,
            actor_name=actor.actor_name,
            created_at=utc_now(),
        )
        db.add(decision)
        record_audit(
            db=db,
            actor=actor,
            action="SIMULATION_DECISION_SAVED",
            entity_type="SIMULATION_RUN",
            entity_id=run.run_id,
            old_value=None,
            new_value={
                "decision_id": decision.decision_id,
                "decision_type": decision.decision_type,
                "selected_recommendation_id": decision.selected_recommendation_id,
            },
            reason=note,
        )
        db.commit()
        return {
            "decision_id": decision.decision_id,
            "run_id": decision.run_id,
            "decision_type": decision.decision_type,
            "decision_note": decision.decision_note,
            "selected_recommendation_id": decision.selected_recommendation_id,
            "actor_id": decision.actor_id,
            "actor_name": decision.actor_name,
            "created_at": utc_iso(decision.created_at),
        }

    def create_plan_draft_from_recommendation(
        self,
        db: Session,
        run_id: str,
        recommendation_id: str,
        req: CreatePlanFromRecommendationRequest,
        actor: ActorContext,
    ) -> dict[str, Any]:
        """Convert a REDISTRIBUTION simulation recommendation into a live-revalidated DRAFT plan.

        Strictly obeys BR-OPS-10 & UC-P4-06 7a:
        - Never auto-approves or auto-executes.
        - Captures a fresh live snapshot from P1 instead of trusting stale simulation state.
        """
        run = db.get(SimulationRunORM, run_id)
        if run is None:
            raise HTTPException(status_code=404, detail=f"Simulation run '{run_id}' not found.")
        if run.status != SimulationRunStatus.COMPLETED.value:
            raise HTTPException(status_code=409, detail="Simulation run must be COMPLETED.")

        rec = next(
            (r for r in run.recommendations if r.recommendation_id == recommendation_id), None
        )
        if rec is None:
            raise HTTPException(
                status_code=404, detail=f"Recommendation '{recommendation_id}' not found."
            )
        if rec.recommendation_type != RecommendationType.REDISTRIBUTION.value:
            raise HTTPException(
                status_code=422,
                detail=f"Only REDISTRIBUTION recommendations can generate a RedistributionPlan draft (got '{rec.recommendation_type}').",
            )

        payload = rec.action_payload or {}
        source_hub_id = payload.get("source_hub_id")
        target_hub_id = payload.get("target_hub_id")
        quantity = int(payload.get("quantity", 1))
        if not source_hub_id or not target_hub_id:
            raise HTTPException(
                status_code=422,
                detail="Recommendation action_payload is missing source_hub_id or target_hub_id.",
            )

        plan_name = req.name or f"[What-if Draft] {rec.title}"
        plan_dto = self.redistribution_service.create_plan(
            db=db,
            req=RedistributionPlanCreateRequest(
                name=plan_name,
                source_hub_id=source_hub_id,
                target_hub_id=target_hub_id,
                quantity=quantity,
                horizon_minutes=60,
                reason=req.reason,
                submit_immediately=False,  # Always DRAFT (BR-OPS-10: never auto-approve!)
                snapshot_id=None,  # Force fresh live snapshot capture (UC-P4-06 7a)
            ),
            actor=actor,
            source_run_id=run.run_id,
            source_recommendation_id=rec.recommendation_id,
        )

        rec.linked_plan_id = plan_dto["plan_id"]
        rec.status = "DRAFT_PLAN_CREATED"
        record_audit(
            db=db,
            actor=actor,
            action="SIMULATION_RECOMMENDATION_TO_DRAFT_PLAN",
            entity_type="SIMULATION_RECOMMENDATION",
            entity_id=rec.recommendation_id,
            old_value={"linked_plan_id": None},
            new_value={"linked_plan_id": plan_dto["plan_id"], "plan_status": plan_dto["status"]},
            reason=req.reason,
        )
        db.commit()
        return plan_dto

    def export_report(
        self, db: Session, run_id: str, fmt: str = "json"
    ) -> tuple[str, str, Any]:
        """Export simulation comparison report in JSON, CSV, or Markdown."""
        results = self.get_run_results(db=db, run_id=run_id)
        fmt_clean = fmt.strip().lower()

        if fmt_clean == "json":
            return "application/json", f"{run_id}_report.json", results

        if fmt_clean == "csv":
            buf = io.StringIO()
            writer = csv.writer(buf)
            writer.writerow(["Section", "Entity", "Metric", "Baseline", "Scenario", "Delta"])
            for metric, b_val in results["baseline_kpis"].items():
                writer.writerow(
                    [
                        "NETWORK_KPI",
                        "ALL_HUBS",
                        metric,
                        b_val,
                        results["scenario_kpis"][metric],
                        results["deltas"][metric],
                    ]
                )
            for h in results["hub_impacts"]:
                for metric in ("available_vehicles", "unmet_demand", "peak_utilization_pct", "available_chargers", "charging_queue"):
                    writer.writerow(
                        [
                            "HUB_IMPACT",
                            h["hub_id"],
                            metric,
                            h["baseline"][metric],
                            h["scenario"][metric],
                            h["delta"].get(metric, ""),
                        ]
                    )
            return "text/csv", f"{run_id}_report.csv", buf.getvalue()

        if fmt_clean in {"md", "markdown"}:
            run_info = results["run"]
            lines = [
                f"# What-if Simulation Report — {run_info['run_id']}",
                "",
                f"- **Scenario**: {run_info['scenario']['name']} (`{run_info['scenario']['scenario_type']}`)",
                f"- **Snapshot ID**: `{run_info['snapshot_id']}`",
                f"- **Engine Version**: `{run_info['engine_version']}`",
                f"- **Operational Isolation Verified**: `{run_info['isolation_verified']}`",
                "",
                "## Network-Level KPI Comparison",
                "",
                "| Metric | Baseline | Scenario | Delta |",
                "|---|---:|---:|---:|",
            ]
            for k, b_val in results["baseline_kpis"].items():
                s_val = results["scenario_kpis"][k]
                d_val = results["deltas"][k]
                sign = "+" if isinstance(d_val, (int, float)) and d_val > 0 else ""
                lines.append(f"| `{k}` | {b_val} | {s_val} | {sign}{d_val} |")
            lines.extend(["", "## Recommendations", ""])
            for rec in results["recommendations"]:
                lines.append(
                    f"- **[{rec['priority_label']}] {rec['title']}** (`{rec['recommendation_type']}`): {rec['rationale']}"
                )
            return "text/markdown", f"{run_id}_report.md", "\n".join(lines)

        raise HTTPException(
            status_code=422, detail="Unsupported export format. Use 'json', 'csv', or 'markdown'."
        )

    def serialize_run(self, db: Session, run: SimulationRunORM) -> dict[str, Any]:
        scenario = db.get(SimulationScenarioORM, run.scenario_id)
        return {
            "run_id": run.run_id,
            "scenario_id": run.scenario_id,
            "snapshot_id": run.snapshot_id,
            "status": run.status,
            "engine_version": run.engine_version,
            "pre_run_source_hash": run.pre_run_source_hash,
            "post_run_source_hash": run.post_run_source_hash,
            "isolation_verified": run.isolation_verified,
            "started_at": utc_iso(run.started_at) if run.started_at else None,
            "completed_at": utc_iso(run.completed_at) if run.completed_at else None,
            "execution_ms": run.execution_ms,
            "error_summary": run.error_summary,
            "cancel_reason": run.cancel_reason,
            "created_by": run.created_by,
            "created_at": utc_iso(run.created_at),
            "message": "Simulation executed on isolated hypothetical workspace; operational data is untouched.",
            "scenario": {
                "name": scenario.name if scenario else "",
                "scenario_type": scenario.scenario_type if scenario else "",
                "description": scenario.description if scenario else None,
                "target_hub_ids": scenario.target_hub_ids if scenario else [],
                "start_offset_minutes": scenario.start_offset_minutes if scenario else 0,
                "duration_minutes": scenario.duration_minutes if scenario else 60,
                "horizon_minutes": scenario.horizon_minutes if scenario else 120,
                "step_minutes": scenario.step_minutes if scenario else 5,
                "parameters": scenario.parameters if scenario else {},
            },
        }

