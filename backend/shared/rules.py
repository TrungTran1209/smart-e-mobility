"""Small pure rules shared by live operations and hypothetical simulation."""

import hashlib

import json

import math

from dataclasses import asdict, is_dataclass

from datetime import datetime, timezone, timedelta

from typing import Any


class DomainError(Exception):
    def __init__(self, code: str, message: str, status: int = 409, **details: Any):
        super().__init__(message)
        self.code, self.message, self.status, self.details = code, message, status, details


def require(
    condition: bool, message: str, code: str = "INVALID_STATE", status: int = 409, **details: Any
) -> None:
    if not condition:
        raise DomainError(code, message, status, **details)


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def parse(value: str | datetime) -> datetime:
    if isinstance(value, datetime):
        result = value
    else:
        try:
            result = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except (ValueError, TypeError):
            raise DomainError("VALIDATION_ERROR", "Thời gian không hợp lệ.", 422)
    require(
        result.tzinfo is not None,
        "Thời gian cần có múi giờ, ví dụ +07:00.",
        "VALIDATION_ERROR",
        422,
    )
    return result.astimezone(timezone.utc)


def iso(value: datetime) -> str:
    return value.astimezone(timezone.utc).isoformat()


def minutes(value: str | datetime, count: float) -> str:
    return iso(parse(value) + timedelta(minutes=count))


def overlap(start: str, end: str, other_start: str, other_end: str) -> bool:
    return parse(start) < parse(other_end) and parse(end) > parse(other_start)


def interval(start: str | None, end: str, now: datetime) -> tuple[str, str]:
    a, b = parse(start) if start else now, parse(end)
    require(
        a < b and b > now,
        "Khoảng giờ phải có bắt đầu trước kết thúc và chưa kết thúc.",
        "VALIDATION_ERROR",
        422,
    )
    require(
        now < min(a + timedelta(minutes=15), b),
        "Đã quá hạn nhận của khoảng giờ này.",
        "BOOKING_EXPIRED",
    )
    return iso(a), iso(b)


def data(value: Any) -> Any:
    return asdict(value) if is_dataclass(value) else value


def checksum(value: Any) -> str:
    def canonical(item: Any) -> Any:
        if isinstance(item, dict):
            return {k: canonical(v) for k, v in sorted(item.items())}
        if isinstance(item, list):
            values = [canonical(v) for v in item]
            if values and all(isinstance(v, dict) and "id" in v for v in values):
                values.sort(key=lambda v: v["id"])
            return values
        return item

    encoded = json.dumps(
        canonical(value), ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
    )
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()
