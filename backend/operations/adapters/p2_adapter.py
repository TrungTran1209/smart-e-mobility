"""P2 Reservation & Student demand signal adapter (MVP seed fixture until P2 API lands)."""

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


class SeededP2ReservationAdapter:
    """Read-only adapter returning forecast demand and active booking/trip signals."""

    def __init__(
        self,
        fixture_path: Optional[Path] = None,
        freshness_threshold_seconds: int = settings.source_freshness_seconds,
        simulated_age_seconds: float = 2.0,
        force_unavailable_error: Optional[str] = None,
    ) -> None:
        self.fixture_path = fixture_path or (
            Path(__file__).resolve().parents[3] / "database" / "seeds" / "p2_demand_fixture.json"
        )
        self.freshness_threshold_seconds = freshness_threshold_seconds
        self.simulated_age_seconds = simulated_age_seconds
        self.force_unavailable_error = force_unavailable_error

    def read_demand_signals(self, horizon_minutes: int = 60) -> SourceReadResult:
        now = utc_now()
        if self.force_unavailable_error:
            return SourceReadResult(
                freshness=SourceFreshnessInfo(
                    module="P2",
                    status=SourceStatus.UNAVAILABLE,
                    source_mode=SourceMode.MVP_SEED_FIXTURE,
                    is_simulated_fixture=True,
                    error=self.force_unavailable_error,
                    integration_note="P2 demand signal source unavailable.",
                ),
                data=None,
                warnings=[f"P2 Reservation signals unavailable: {self.force_unavailable_error}"],
            )

        raw = json.loads(self.fixture_path.read_text(encoding="utf-8"))
        hub_demand_raw: dict[str, dict[str, Any]] = copy.deepcopy(raw.get("hub_demand", {}))
        normalized_hubs: dict[str, dict[str, Any]] = {}

        for hub_id, entry in hub_demand_raw.items():
            if horizon_minutes <= 30:
                forecast = int(round(entry.get("forecast_demand_30m", 0) * (horizon_minutes / 30.0)))
            elif horizon_minutes <= 60:
                d30 = entry.get("forecast_demand_30m", 0)
                d60 = entry.get("forecast_demand_60m", d30)
                ratio = (horizon_minutes - 30) / 30.0
                forecast = int(round(d30 + (d60 - d30) * ratio))
            else:
                d60 = entry.get("forecast_demand_60m", 0)
                d120 = entry.get("forecast_demand_120m", d60 * 2)
                ratio = (horizon_minutes - 60) / 60.0
                forecast = int(round(d60 + (d120 - d60) * ratio))

            expected_returns = int(
                round(entry.get("expected_returns_60m", 0) * (horizon_minutes / 60.0))
            )
            normalized_hubs[hub_id] = {
                "hub_id": hub_id,
                "active_reservations": int(entry.get("active_reservations", 0)),
                "active_trips": int(entry.get("active_trips", 0)),
                "forecast_demand": max(0, forecast),
                "expected_returns": max(0, expected_returns),
                "safety_reserve": int(entry.get("safety_reserve", settings.default_safety_reserve)),
                "is_assumed_profile": True,
            }

        payload = {
            "horizon_minutes": horizon_minutes,
            "hub_demand": normalized_hubs,
            "travel_minutes": copy.deepcopy(raw.get("travel_minutes", {})),
        }
        updated_dt = now - timedelta(seconds=self.simulated_age_seconds)
        is_stale = self.simulated_age_seconds > self.freshness_threshold_seconds
        version_hash = compute_canonical_hash(payload)[:12]

        return SourceReadResult(
            freshness=SourceFreshnessInfo(
                module="P2",
                status=SourceStatus.STALE if is_stale else SourceStatus.FRESH,
                source_mode=SourceMode.MVP_SEED_FIXTURE,
                is_simulated_fixture=True,
                updated_at=utc_iso(updated_dt),
                age_seconds=round(self.simulated_age_seconds, 1),
                version=f"p2-seed-{version_hash}",
                integration_note=(
                    "Integration Gap (A-01): Using MVP seed fixture because backend/reservation "
                    "API is not yet implemented."
                ),
            ),
            data=payload,
            warnings=[],
        )

