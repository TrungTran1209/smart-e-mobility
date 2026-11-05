"""Centralized configuration for Smart E-Mobility Hub (P4 Operations & Simulation)."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
DEFAULT_SQLITE_PATH = ROOT_DIR / "database" / "smart_emobility_p4.db"


@dataclass(frozen=True)
class OperationsSettings:
    """Configurable operational thresholds and integration settings."""

    database_url: str = field(
        default_factory=lambda: os.getenv(
            "DATABASE_URL", f"sqlite:///{DEFAULT_SQLITE_PATH.as_posix()}"
        )
    )
    enable_campus_demo_extension: bool = field(
        default_factory=lambda: os.getenv("ENABLE_P4_CAMPUS_EXTENSION", "true").lower()
        in {"1", "true", "yes"}
    )
    capacity_warning_threshold_pct: float = 80.0
    critical_utilization_threshold_pct: float = 95.0
    low_battery_threshold_pct: int = 25
    source_freshness_seconds: int = 300
    stale_approval_max_age_seconds: int = 300
    default_safety_reserve: int = 1
    default_dispatch_capacity: int = 6
    simulation_engine_version: str = "p4-sim-1.0.0"

    # Hub zone mapping (read-only enrichment when P1 Hub model has no zone column)
    hub_zones: dict[str, str] = field(
        default_factory=lambda: {
            "HUB_METRO": "EAST_GATE",
            "HUB_LIBRARY": "CENTRAL_ACADEMIC",
            "HUB_DORM_A": "NORTH_DORM",
            "HUB_CAMPUS_EAST": "EAST_GATE",
            "HUB_SERVICE": "SOUTH_SERVICE",
        }
    )

    # Estimated inter-hub transfer duration in minutes (Assumption A-08: labeled estimated)
    default_transfer_minutes: int = 18


settings = OperationsSettings()

