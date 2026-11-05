"""Immutable OperationalSnapshot capture and freshness validation service."""

from __future__ import annotations

import copy
import uuid
from datetime import timezone
from typing import Any, Optional

from fastapi import HTTPException
from sqlalchemy.orm import Session

from backend.operations.adapters import (
    P1MobilityAdapter,
    SeededP2ReservationAdapter,
    SeededP3ChargingAdapter,
    compute_canonical_hash,
)
from backend.operations.orm_models import OperationalSnapshotORM
from backend.shared.contracts import P1MobilityPort, P2DemandPort, P3ChargingPort, SourceStatus, utc_iso, utc_now
from config.settings import settings


class SnapshotService:
    """Captures read-only snapshots from P1/P2/P3 without mutating operational sources."""

    def __init__(
        self,
        p1_adapter: Optional[P1MobilityPort] = None,
        p2_adapter: Optional[P2DemandPort] = None,
        p3_adapter: Optional[P3ChargingPort] = None,
    ) -> None:
        self.p1_adapter = p1_adapter or P1MobilityAdapter()
        self.p2_adapter = p2_adapter or SeededP2ReservationAdapter()
        self.p3_adapter = p3_adapter or SeededP3ChargingAdapter()

    def compute_live_operational_hashes(self, horizon_minutes: int = 60) -> dict[str, str]:
        """Compute SHA-256 hashes of current P1/P2/P3 operational states."""
        p1_res = self.p1_adapter.read_operational_state()
        p2_res = self.p2_adapter.read_demand_signals(horizon_minutes=horizon_minutes)
        p3_res = self.p3_adapter.read_charging_telemetry()
        hashes = {
            "P1": compute_canonical_hash(p1_res.data) if p1_res.data is not None else "UNAVAILABLE",
            "P2": compute_canonical_hash(p2_res.data) if p2_res.data is not None else "UNAVAILABLE",
            "P3": compute_canonical_hash(p3_res.data) if p3_res.data is not None else "UNAVAILABLE",
        }
        hashes["COMBINED"] = compute_canonical_hash(hashes)
        return hashes

    def capture_snapshot(
        self,
        db: Session,
        horizon_minutes: int = 60,
        require_p1: bool = True,
    ) -> OperationalSnapshotORM:
        """Capture and persist an immutable snapshot across P1, P2, and P3."""
        p1_res = self.p1_adapter.read_operational_state()
        p2_res = self.p2_adapter.read_demand_signals(horizon_minutes=horizon_minutes)
        p3_res = self.p3_adapter.read_charging_telemetry()

        if require_p1 and (
            p1_res.freshness.status == SourceStatus.UNAVAILABLE or p1_res.data is None
        ):
            raise HTTPException(
                status_code=503,
                detail="Cannot capture operational snapshot because P1 Mobility source is unavailable.",
            )

        payload = {
            "horizon_minutes": horizon_minutes,
            "p1": copy.deepcopy(p1_res.data),
            "p2": copy.deepcopy(p2_res.data),
            "p3": copy.deepcopy(p3_res.data),
        }
        source_versions = {
            "P1": p1_res.freshness.version,
            "P2": p2_res.freshness.version,
            "P3": p3_res.freshness.version,
        }
        source_freshness = {
            "P1": p1_res.freshness.model_dump(),
            "P2": p2_res.freshness.model_dump(),
            "P3": p3_res.freshness.model_dump(),
        }
        source_hashes = {
            "P1": compute_canonical_hash(p1_res.data) if p1_res.data is not None else "UNAVAILABLE",
            "P2": compute_canonical_hash(p2_res.data) if p2_res.data is not None else "UNAVAILABLE",
            "P3": compute_canonical_hash(p3_res.data) if p3_res.data is not None else "UNAVAILABLE",
        }
        source_hashes["COMBINED"] = compute_canonical_hash(source_hashes)
        checksum = compute_canonical_hash(payload)

        snapshot = OperationalSnapshotORM(
            snapshot_id=f"SNP-2026-{uuid.uuid4().hex[:8].upper()}",
            captured_at=utc_now(),
            source_versions=source_versions,
            source_freshness=source_freshness,
            source_hashes=source_hashes,
            payload=payload,
            checksum=checksum,
            is_immutable=True,
        )
        db.add(snapshot)
        db.flush()
        return snapshot

    @staticmethod
    def is_snapshot_fresh(
        snapshot: OperationalSnapshotORM,
        max_age_seconds: int = settings.stale_approval_max_age_seconds,
    ) -> bool:
        """Validate both snapshot capture age and underlying P1 source freshness (BR-OPS-12)."""
        p1_meta = (snapshot.source_freshness or {}).get("P1", {})
        if p1_meta.get("status") in {SourceStatus.STALE.value, SourceStatus.UNAVAILABLE.value}:
            return False

        captured = snapshot.captured_at
        if captured.tzinfo is None:
            captured = captured.replace(tzinfo=timezone.utc)
        age = (utc_now() - captured).total_seconds()
        return age <= max_age_seconds

    @staticmethod
    def serialize_snapshot_meta(snapshot: OperationalSnapshotORM) -> dict[str, Any]:
        return {
            "snapshot_id": snapshot.snapshot_id,
            "captured_at": utc_iso(snapshot.captured_at),
            "source_versions": snapshot.source_versions,
            "source_freshness": snapshot.source_freshness,
            "source_hashes": snapshot.source_hashes,
            "checksum": snapshot.checksum,
            "is_immutable": snapshot.is_immutable,
        }
