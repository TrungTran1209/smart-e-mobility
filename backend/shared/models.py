"""Business records owned by this module; no SQL or HTTP dependencies."""

from dataclasses import dataclass
from typing import Any


@dataclass
class Clock:
    id: str = "campus"
    offset_minutes: float = 0
    processed_at: str | None = None


@dataclass
class Audit:
    id: str
    at: str
    actor_id: str
    action: str
    entity_type: str
    entity_id: str
    old_value: Any = None
    new_value: Any = None
