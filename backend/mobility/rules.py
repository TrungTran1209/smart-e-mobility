"""Pure Hub redirect scoring shared with simulation."""

import math
from backend.shared.rules import require


def rank_alternatives(state: list[dict], origin_id: str, intent: str, at: str) -> dict:
    """Pure Haversine scoring, used unchanged by P1 API and P4 engine."""
    require(
        intent in {"pickup", "return", "charging"}, "Ý định không hợp lệ.", "VALIDATION_ERROR", 422
    )
    origin = next((h for h in state if h["hub"]["id"] == origin_id), None)
    require(origin is not None, "Không tìm thấy Hub.", "NOT_FOUND", 404)
    h, r = origin["hub"], origin["resources"]
    reasons = []
    if not h["active"]:
        reasons.append("HUB_INACTIVE")
    if intent == "pickup" and r["available_vehicles"] <= 1:
        reasons.append("LOW_VEHICLE_SUPPLY")
    if intent == "return":
        if r["spaces_available_for_return"] == 0:
            reasons.append("NO_RETURN_SPACE")
        if (
            r["effective_utilization_percent"] is not None
            and r["effective_utilization_percent"] >= 80
        ):
            reasons.append("HIGH_UTILIZATION")
    if intent == "charging":
        if r["available_chargers"] == 0:
            reasons.append("NO_FREE_CHARGER")
        if r["queued_charging_requests"] >= 2:
            reasons.append("CHARGING_QUEUE")
    candidates = []
    if reasons:
        for row in state:
            c, m = row["hub"], row["resources"]
            if c["id"] == origin_id or not c["active"]:
                continue
            if intent == "pickup" and m["available_vehicles"] < 1:
                continue
            if intent in {"return", "charging"} and m["spaces_available_for_return"] < 1:
                continue
            if intent == "charging":
                eta, old_eta = m["estimated_wait_minutes"], r["estimated_wait_minutes"]
                better_eta = eta is not None and (old_eta is None or eta <= old_eta - 5)
                if m["working_chargers"] == 0 or not (m["available_chargers"] > 0 or better_eta):
                    continue
            if intent != "charging" and m["effective_utilization_percent"] is None:
                continue
            lat1, lat2 = math.radians(h["latitude"]), math.radians(c["latitude"])
            dl = math.radians(c["latitude"] - h["latitude"])
            dn = math.radians(c["longitude"] - h["longitude"])
            a = math.sin(dl / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dn / 2) ** 2
            distance = 2 * 6371000 * math.asin(math.sqrt(max(0, min(1, a))))
            ds = 100 * max(0, 1 - distance / 2000)
            resource = m[
                {
                    "pickup": "available_vehicles",
                    "return": "spaces_available_for_return",
                    "charging": "available_chargers",
                }[intent]
            ]
            rs = 100 * min(resource / (2 if intent == "charging" else 5), 1)
            congestion = (
                (
                    100 * max(0, 1 - m["estimated_wait_minutes"] / 60)
                    if m["estimated_wait_minutes"] is not None
                    else 0
                )
                if intent == "charging"
                else max(0, 100 - m["effective_utilization_percent"])
            )
            score = 0.50 * ds + 0.35 * rs + 0.15 * congestion
            label = {
                "pickup": "xe có thể thuê",
                "return": "chỗ nhận xe",
                "charging": "cổng có thể cấp",
            }[intent]
            candidates.append(
                {
                    "hub_id": c["id"],
                    "name": c["name"],
                    "_distance": distance,
                    "_score": score,
                    "distance_meters": math.floor(distance + 0.5),
                    "walk_minutes": max(1, math.floor(distance / 75 + 0.5)),
                    "redirect_score": round(score, 2),
                    "score_components": {
                        "distance": round(ds, 2),
                        "resource_availability": round(rs, 2),
                        "low_congestion": round(congestion, 2),
                    },
                    "reason": f"Cách khoảng {math.floor(distance + .5)} m; còn {resource} {label}. Khoảng cách đường chim bay, cần kiểm tra lại khi xác nhận.",
                    **m,
                }
            )
    candidates.sort(key=lambda c: (-c["_score"], c["_distance"], c["hub_id"]))
    for c in candidates:
        c.pop("_score")
        c.pop("_distance")
    return {
        "origin_hub_id": origin_id,
        "intent": intent,
        "generated_at": at,
        "should_redirect": bool(reasons),
        "reason_codes": reasons,
        "origin": r,
        "alternatives": candidates[:2],
        "empty_reason": (
            "Chưa có Hub khác đáp ứng điều kiện." if reasons and not candidates else None
        ),
    }
