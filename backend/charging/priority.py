"""Pure charging priority shared with simulation."""

import math
from datetime import datetime
from backend.shared.rules import parse


def priority(
    battery: float, queued_at: str, now: datetime, critical: bool, booking: bool, request_id: str
) -> tuple:
    waited = max(0, (now - parse(queued_at)).total_seconds() / 60)
    bucket = -1 if waited >= 45 else math.floor(battery / 10)
    return (not critical, not booking, bucket, queued_at, request_id)
