from backend.shared.rules import overlap


def test_intervals_are_half_open():
    assert not overlap(
        "2026-01-01T10:00:00+07:00",
        "2026-01-01T11:00:00+07:00",
        "2026-01-01T11:00:00+07:00",
        "2026-01-01T12:00:00+07:00",
    )
    assert overlap(
        "2026-01-01T10:00:00+07:00",
        "2026-01-01T11:00:00+07:00",
        "2026-01-01T10:59:00+07:00",
        "2026-01-01T12:00:00+07:00",
    )
