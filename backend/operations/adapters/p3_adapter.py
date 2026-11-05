"""P3 Charging read-only adapter (MVP seed fixture until P3 Charging API lands)."""

from __future__ import annotations

import copy
import json
from datetime import timedelta
from pathlib import Path
from typing import Any, Optional

from backend.operations.adapters.p1_adapter import compute_canonical_hash
from backend.shared.contracts import (
    SourceFreshnessInfo,
    SourceMode,
    SourceReadResult,
    SourceStatus,
    utc_iso,
    utc_now,
)
from config.settings import settings


class SeededP3ChargingAdapter:
    """Read-only adapter providing charger statuses, sessions, and priority queue telemetry."""

    def __init__(
        self,
        fixture_path: Optional[Path] = None,
        freshness_threshold_seconds: int = settings.source_freshness_seconds,
        simulated_age_seconds: float = 3.0,
        force_unavailable_error: Optional[str] = None,
    ) -> None:
        self.fixture_path = fixture_path or (
            Path(__file__).resolve().parents[3] / "database" / "seeds" / "p3_charging_fixture.json"
        )
        self.freshness_threshold_seconds = freshness_threshold_seconds
        self.simulated_age_seconds = simulated_age_seconds
        self.force_unavailable_error = force_unavailable_error

    def read_charging_telemetry(self) -> SourceReadResult:
        now = utc_now()
        if self.force_unavailable_error:
            return SourceReadResult(
                freshness=SourceFreshnessInfo(
                    module="P3",
                    status=SourceStatus.UNAVAILABLE,
                    source_mode=SourceMode.MVP_SEED_FIXTURE,
                    is_simulated_fixture=True,
                    error=self.force_unavailable_error,
                    integration_note="P3 Charging telemetry unavailable.",
                ),
                data=None,
                warnings=[f"P3 Charging unavailable: {self.force_unavailable_error}"],
            )

        raw = json.loads(self.fixture_path.read_text(encoding="utf-8"))
        points: list[dict[str, Any]] = copy.deepcopy(raw.get("charging_points", []))
        sessions: list[dict[str, Any]] = copy.deepcopy(raw.get("charging_sessions", []))
        queue: list[dict[str, Any]] = copy.deepcopy(raw.get("priority_queue", []))

        payload = {
            "charging_points": points,
            "charging_sessions": sessions,
            "priority_queue": queue,
        }
        updated_dt = now - timedelta(seconds=self.simulated_age_seconds)
        is_stale = self.simulated_age_seconds > self.freshness_threshold_seconds
        version_hash = compute_canonical_hash(payload)[:12]

        return SourceReadResult(
            freshness=SourceFreshnessInfo(
                module="P3",
                status=SourceStatus.STALE if is_stale else SourceStatus.FRESH,
                source_mode=SourceMode.MVP_SEED_FIXTURE,
                is_simulated_fixture=True,
                updated_at=utc_iso(updated_dt),
                age_seconds=round(self.simulated_age_seconds, 1),
                version=f"p3-seed-{version_hash}",
                integration_note=(
                    "Integration Gap (A-03): Read-only MVP seed fixture because backend/charging "
                    "API is not yet implemented."
                ),
            ),
            data=payload,
            warnings=[],
        )

