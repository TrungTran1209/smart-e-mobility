from datetime import datetime, timezone, timedelta
from backend.shared.rules import iso
from backend.charging.priority import priority


def test_priority_tiers_and_starvation_boundary():
    now = datetime(2026, 1, 1, tzinfo=timezone.utc)
    queued = lambda wait: iso(now - timedelta(minutes=wait))
    critical = priority(90, queued(0), now, True, False, "critical")
    booking = priority(90, queued(0), now, False, True, "booking")
    promoted = priority(90, queued(45), now, False, False, "promoted")
    low = priority(5, queued(0), now, False, False, "low")
    unpromoted = priority(90, queued(44.999), now, False, False, "unpromoted")
    assert critical < booking < promoted < low < unpromoted
