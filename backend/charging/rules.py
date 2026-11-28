"""Pure queue/ETA read model shared by live P3 and P4 simulation."""

from datetime import timedelta
from backend.shared.rules import parse
from backend.charging.priority import priority


def charging_metrics(
    points, sessions, requests, vehicles, private_vehicles, bookings, hub_id, now, rate=1.0
):
    points = [p for p in points if p["hub_id"] == hub_id and p["status"] != "Faulty"]
    requests = [r for r in requests if r["hub_id"] == hub_id]
    battery = {("SHARED", v["id"]): v["battery_percent"] for v in vehicles}
    battery.update({("PRIVATE", v["id"]): v["battery_percent"] for v in private_vehicles})
    windows = [
        r
        for r in requests
        if r["status"] in {"SCHEDULED", "ACTIVE"} and r.get("start_time") and r.get("end_time")
    ]
    held = {
        r["charging_point_id"]
        for r in windows
        if r["status"] == "SCHEDULED" and parse(r["start_time"]) <= now < parse(r["end_time"])
    }
    queue = [r for r in requests if r["status"] == "QUEUED"]

    def key(r):
        upcoming = r["vehicle_type"] == "SHARED" and any(
            b["vehicle_id"] == r["vehicle_id"]
            and b["status"] == "RESERVED"
            and now <= parse(b["start_time"]) <= now + timedelta(minutes=60)
            for b in bookings
        )
        return priority(
            battery[(r["vehicle_type"], r["vehicle_id"])],
            r["queued_at"],
            now,
            r["operator_override"] or r["is_interrupted"],
            upcoming,
            r["id"],
        )

    queue.sort(key=key)
    times = {p["id"]: now for p in points}
    for session in sessions:
        if session["status"] == "ACTIVE" and session["charging_point_id"] in times:
            times[session["charging_point_id"]] = max(now, parse(session["estimated_end_time"]))

    def slot(pid, at, duration):
        for r in sorted(
            (r for r in windows if r.get("charging_point_id") == pid), key=lambda r: r["start_time"]
        ):
            if at < parse(r["end_time"]) and at + timedelta(minutes=duration) > parse(
                r["start_time"]
            ):
                at = parse(r["end_time"])
        return at

    waits = {}
    for r in queue:
        duration = max(0, (100 - battery[(r["vehicle_type"], r["vehicle_id"])]) / rate)
        if times:
            pid = min(times, key=lambda p: (slot(p, times[p], duration), p))
            start = slot(pid, times[pid], duration)
            waits[r["id"]] = max(0, (start - now).total_seconds() / 60)
            times[pid] = start + timedelta(minutes=duration)
        else:
            waits[r["id"]] = None
    eta = (
        max(0, (min(slot(p, t, 1) for p, t in times.items()) - now).total_seconds() / 60)
        if times
        else None
    )
    return {
        "available_chargers": sum(
            p["status"] == "Available" and p["id"] not in held for p in points
        ),
        "working_chargers": len(points),
        "queued_charging_requests": len(queue),
        "estimated_wait_minutes": eta,
        "request_waits": waits,
    }
