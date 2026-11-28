"""Business records owned by this module; no SQL or HTTP dependencies."""

from dataclasses import dataclass, field
from typing import Any


@dataclass
class Snapshot:
    id: str
    captured_at: str
    horizon_minutes: float
    payload: dict[str, Any]
    model_parameters: dict[str, Any]
    checksum: str


@dataclass
class SimulationRun:
    id: str
    snapshot_id: str
    created_at: str
    input: dict[str, Any]
    resolved_parameters: dict[str, Any]
    pre_run_source_hash: str
    post_run_source_hash: str
    status: str = "COMPLETED"
    error_message: str | None = None
    isolation_verified: bool = False
    source_hashes_match: bool = False
    live_state_changed_during_run: bool = False
    result: dict[str, Any] = field(default_factory=dict)
