"""P4: snapshot orchestration, fair A/B comparison and reviewable plan drafts."""

import copy
import math
from backend.reservation.models import Booking, ParkingBooking, PrivateVehicle, Rental
from backend.charging.models import ChargeRequest, ChargeSession, Point
from backend.mobility.models import Hub, Space, Vehicle
from backend.operations.models import Incident, Plan, TransferItem
from backend.simulation.models import SimulationRun, Snapshot
from backend.shared.rules import data, iso, require, checksum
from backend.simulation.engine import SCENARIOS, run_engine, Workspace
from backend.shared.common import get, staff, new_id, audit

STATE_TYPES = {
    "hubs": Hub,
    "vehicles": Vehicle,
    "spaces": Space,
    "private_vehicles": PrivateVehicle,
    "bookings": Booking,
    "rentals": Rental,
    "parking_bookings": ParkingBooking,
    "points": Point,
    "requests": ChargeRequest,
    "sessions": ChargeSession,
    "incidents": Incident,
    "plans": Plan,
    "transfer_items": TransferItem,
}


class SimulationService:
    def __init__(self, context):
        self.ctx = context
        self.engine = run_engine

    def state(self, tx):
        return {
            key: [data(row) for row in tx.repo(kind).list()] for key, kind in STATE_TYPES.items()
        }

    def source_hash(self, tx):
        return checksum(self.state(tx))

    def capture(self, tx, horizon):
        payload = self.state(tx)
        model = {
            "charge_rate_percent_per_minute": self.ctx.charging.RATE,
            "safety_reserve": 1,
            "travel_minutes": 18,
        }
        snapshot = Snapshot(
            new_id("SNP"),
            iso(tx.now),
            horizon,
            payload,
            model,
            checksum({"payload": payload, "model_parameters": model}),
        )
        tx.repo(Snapshot).add(snapshot)
        return snapshot

    def normalize(self, snapshot, input):
        result = copy.deepcopy(input)
        kind = result["scenario_type"]
        require(kind in SCENARIOS, "Kịch bản không hợp lệ.", "VALIDATION_ERROR", 422)
        hubs = {h["id"]: h for h in snapshot.payload["hubs"]}
        target = hubs.get(result["target_hub_id"])
        require(
            target is not None and target["active"],
            "Hub mô phỏng cần tồn tại và đang hoạt động.",
            "VALIDATION_ERROR",
            422,
        )
        horizon, step = result["horizon_minutes"], result["step_minutes"]
        require(
            0 < step <= horizon and horizon / step <= 1000,
            "Bước thời gian phải dương, không vượt horizon; tối đa 1000 mốc xuất kết quả.",
            "VALIDATION_ERROR",
            422,
        )
        supplied = result.get("parameters", {})
        allowed = {
            "demand_increase_percent",
            "closed_parking_spaces",
            "charging_demand_increase_percent",
            "failed_charging_points",
            "source_hub_id",
            "clustering_vehicle_count",
            "pre_transfers",
        }
        require(
            set(supplied).issubset(allowed),
            "Tham số mô phỏng không được hỗ trợ.",
            "VALIDATION_ERROR",
            422,
        )
        params = {key: 0 for key in allowed - {"pre_transfers", "source_hub_id"}}
        params.update(source_hub_id=None, pre_transfers=[])
        for key, default in SCENARIOS[kind][1].items():
            params[key] = supplied.get(key, default)
        params["pre_transfers"] = supplied.get("pre_transfers", [])
        require(
            isinstance(params["pre_transfers"], list),
            "Pre-transfers cần là danh sách.",
            "VALIDATION_ERROR",
            422,
        )
        for key, value in params.items():
            if key not in {"source_hub_id", "pre_transfers"}:
                require(
                    isinstance(value, (float, int))
                    and not isinstance(value, bool)
                    and math.isfinite(value)
                    and value >= 0,
                    "Tham số số phải hữu hạn và không âm.",
                    "VALIDATION_ERROR",
                    422,
                )
        field = next(k for k in SCENARIOS[kind][1] if k != "source_hub_id")
        require(params[field] > 0, "Mức tác động phải lớn hơn 0.", "VALIDATION_ERROR", 422)
        ws = Workspace(data(snapshot), params)
        if kind == "HUB_CAPACITY_STRESS":
            require(
                isinstance(params[field], int) and params[field] <= len(ws.spaces(target["id"])),
                "Số chỗ đóng phải nguyên và không vượt chỗ trống có thể đóng.",
                "VALIDATION_ERROR",
                422,
            )
        if kind == "CHARGER_FAILURE":
            available = sum(
                p["hub_id"] == target["id"] and p["status"] != "Faulty"
                for p in snapshot.payload["points"]
            )
            require(
                isinstance(params[field], int) and params[field] <= available,
                "Số cổng hỏng phải nguyên và không vượt cổng đang hoạt động.",
                "VALIDATION_ERROR",
                422,
            )
        if kind == "VEHICLE_CLUSTERING":
            source = hubs.get(params["source_hub_id"])
            require(
                source
                and source["active"]
                and source["id"] != target["id"]
                and isinstance(params[field], int)
                and params[field] <= len(ws.eligible(source["id"])),
                "Nguồn hoặc số xe tập trung không hợp lệ.",
                "VALIDATION_ERROR",
                422,
            )
        for entry in params["pre_transfers"]:
            require(
                isinstance(entry, dict)
                and set(entry) == {"source_hub_id", "target_hub_id", "quantity", "apply_at_minute"},
                "Can thiệp cần nguồn, đích, số xe và phút áp dụng.",
                "VALIDATION_ERROR",
                422,
            )
            source, destination = hubs.get(entry["source_hub_id"]), hubs.get(entry["target_hub_id"])
            require(
                source
                and destination
                and source["active"]
                and destination["active"]
                and source["id"] != destination["id"],
                "Hub can thiệp không hợp lệ.",
                "VALIDATION_ERROR",
                422,
            )
            require(
                isinstance(entry["quantity"], int)
                and not isinstance(entry["quantity"], bool)
                and entry["quantity"] > 0,
                "Số xe can thiệp phải là số nguyên dương.",
                "VALIDATION_ERROR",
                422,
            )
            at = entry["apply_at_minute"]
            require(
                isinstance(at, (int, float)) and math.isfinite(at) and 0 <= at <= horizon,
                "Phút can thiệp phải thuộc horizon.",
                "VALIDATION_ERROR",
                422,
            )
        result["parameters"] = params
        result["snapshot_id"] = snapshot.id
        return result

    def create(self, actor, input):
        staff(actor)

        def execute(internal=False):
            def prepare(tx):
                snapshot = (
                    get(tx, Snapshot, input["snapshot_id"])
                    if input.get("snapshot_id")
                    else self.capture(tx, input["horizon_minutes"])
                )
                normalized = self.normalize(snapshot, input)
                return snapshot, normalized, self.source_hash(tx), iso(tx.now)

            snapshot, normalized, before_hash, created_at = self.ctx.command(
                prepare, internal=internal
            )
            run = SimulationRun(
                new_id("RUN"),
                snapshot.id,
                created_at,
                normalized,
                normalized["parameters"],
                before_hash,
                "",
            )
            before_input = checksum(data(snapshot))
            try:
                result = self.engine(data(snapshot), normalized)
                run.result = {"run_id": run.id, **result}
                run.isolation_verified = (
                    result["isolation_verified"] and checksum(data(snapshot)) == before_input
                )
            except Exception as exc:
                run.status, run.error_message = "FAILED", str(exc)
                run.isolation_verified = checksum(data(snapshot)) == before_input
            with self.ctx.db.read() as tx:
                run.post_run_source_hash = self.source_hash(tx)
            run.source_hashes_match = run.pre_run_source_hash == run.post_run_source_hash
            run.live_state_changed_during_run = not run.source_hashes_match

            def save(tx):
                tx.repo(SimulationRun).add(run)
                audit(
                    tx,
                    actor,
                    "SIMULATION_" + run.status,
                    run,
                    after={
                        "snapshot_id": run.snapshot_id,
                        "source_hashes_match": run.source_hashes_match,
                        "isolation_verified": run.isolation_verified,
                    },
                )

            # Saving a report must not reconcile live state between hash and report.
            with self.ctx.coordinator.command(internal=internal):
                with self.ctx.db.write() as tx:
                    save(tx)
            return self.public_run(run)

        if self.ctx.settings.demo_enabled:
            with self.ctx.coordinator.exclusive():
                return execute(True)
        return execute()

    @staticmethod
    def public_run(run):
        result = data(run)
        result.pop("result")
        return result

    def comparison(self, tx, actor, run_a, run_b):
        staff(actor)
        require(run_a != run_b, "Cần chọn hai lượt chạy khác nhau.", "VALIDATION_ERROR", 422)
        a, b = get(tx, SimulationRun, run_a), get(tx, SimulationRun, run_b)
        require(a.status == b.status == "COMPLETED", "Cả hai lượt chạy cần hoàn tất.")
        sa, sb = get(tx, Snapshot, a.snapshot_id), get(tx, Snapshot, b.snapshot_id)
        same = sa.id == sb.id and sa.checksum == sb.checksum
        background = lambda r: {
            k: v for k, v in r.input.items() if k not in {"snapshot_id", "parameters"}
        } | {"parameters": {k: v for k, v in r.resolved_parameters.items() if k != "pre_transfers"}}
        warnings = []
        fair = same and background(a) == background(b)
        if not same:
            warnings.append("Hai run khác snapshot; không thể quy khác biệt riêng cho can thiệp.")
        if background(a) != background(b):
            warnings.append("Cấu hình nền khác nhau.")
        if fair and a.result["baseline"] != b.result["baseline"]:
            fair = False
            warnings.append("MODEL_BASELINE_MISMATCH")
        metrics = {}
        for key, av in a.result["scenario"].items():
            bv = b.result["scenario"][key]
            difference = bv - av if av is not None and bv is not None else None
            percent = (
                difference / abs(av) * 100
                if difference is not None and av
                else 0 if av == bv == 0 else None
            )
            if av == 0 and bv not in {None, 0}:
                warnings.append(f"{key}: giá trị A=0, không tính phần trăm tương đối.")
            better = (
                "HIGHER"
                if key == "served_demand"
                else (
                    "CONTEXT"
                    if key in {"available_vehicles", "effective_utilization_percent"}
                    else "LOWER"
                )
            )
            metrics[key] = {
                "a": av,
                "b": bv,
                "absolute_delta": difference,
                "percent_change": percent,
                "unit": (
                    "PERCENTAGE_POINTS"
                    if "percent" in key
                    else "MINUTES" if "minutes" in key else "COUNT"
                ),
                "better_when": better,
                "improved": (
                    None
                    if difference is None or better == "CONTEXT"
                    else difference > 0 if better == "HIGHER" else difference < 0
                ),
            }
        ta = {f["minute"]: f for f in a.result["timeline"]}
        tb = {f["minute"]: f for f in b.result["timeline"]}
        frames = [
            {
                "minute": minute,
                "baseline_a": ta.get(minute, {}).get("baseline"),
                "baseline_b": tb.get(minute, {}).get("baseline"),
                "scenario_a": ta.get(minute, {}).get("scenario"),
                "scenario_b": tb.get(minute, {}).get("scenario"),
            }
            for minute in sorted(set(ta) | set(tb))
        ]
        return {
            "run_a": a.id,
            "run_b": b.id,
            "snapshot_a": sa.id,
            "snapshot_b": sb.id,
            "same_snapshot": same,
            "fair_comparison": fair,
            "warnings": warnings,
            "improvement_delta": metrics,
            "timeline_compare": frames,
        }

    def drafts(self, tx, actor, run_id):
        staff(actor)
        run = get(tx, SimulationRun, run_id)
        entries = run.resolved_parameters["pre_transfers"]
        require(
            run.status == "COMPLETED"
            and entries
            and len(run.result["pre_transfer_outcomes"]) == len(entries)
            and all(o["status"] == "APPLIED" for o in run.result["pre_transfer_outcomes"]),
            "Phương án cần có tất cả can thiệp được áp dụng thành công.",
            "CONSTRAINT_VIOLATION",
        )
        plans, warnings, used = [], [], set()
        created = False
        for index, entry in enumerate(entries):
            key = f"{run_id}:{index}"
            existing = tx.repo(Plan).list(origin_key=key)
            if existing:
                plans.append(self.ctx.operations.plan_payload(tx, existing[0]))
                used.update(existing[0].vehicle_ids)
                continue
            get(tx, Hub, entry["source_hub_id"])
            get(tx, Hub, entry["target_hub_id"])
            eligible = [
                v
                for v in self.ctx.operations.eligible(tx, entry["source_hub_id"])
                if v.id not in used
            ]
            ids = [v.id for v in eligible[: entry["quantity"]]]
            if len(ids) < entry["quantity"]:
                warnings.append(
                    f"Can thiệp {index + 1}: live chỉ chọn được {len(ids)}/{entry['quantity']} xe; cần review trước duyệt."
                )
            used.update(ids)
            plan = Plan(
                new_id("PLAN"),
                entry["source_hub_id"],
                entry["target_hub_id"],
                ids,
                entry["quantity"],
                actor.id,
                iso(tx.now),
                "DRAFT",
                simulation_origin={
                    "run_id": run.id,
                    "pre_transfer_index": index,
                    "apply_at_minute": entry["apply_at_minute"],
                },
                origin_key=key,
            )
            tx.repo(Plan).add(plan)
            audit(tx, actor, "SIMULATION_DRAFT_CREATED", plan)
            plans.append(self.ctx.operations.plan_payload(tx, plan))
            created = True
        return {"plans": plans, "warnings": warnings, "created": created}
