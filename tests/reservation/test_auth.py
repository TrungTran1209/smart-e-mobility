import pytest


from backend.shared.passwords import PBKDF2Passwords
from conftest import read, post, reserve


def test_identity_cannot_be_spoofed_and_student_cannot_elevate(campus, actors):
    _, anonymous = campus
    assert (
        anonymous.get(
            "/api/v1/mobility/hubs", headers={"X-Actor-Id": "OP-01", "X-Actor-Role": "SUPERVISOR"}
        ).status_code
        == 401
    )
    body = {
        "name": "Test Student",
        "email": "test@campus.demo",
        "student_number": "2299999",
        "password": "StrongPass123",
    }
    assert (
        anonymous.post("/api/v1/auth/register", json={**body, "role": "SUPERVISOR"}).status_code
        == 422
    )
    user = post(anonymous, "/auth/register", body, expected=201)
    assert user["role"] == "STUDENT" and "password_hash" not in user
    assert anonymous.post("/api/v1/auth/register", json=body).status_code == 409
    post(anonymous, "/auth/login", {"identifier": "2299999", "password": "StrongPass123"})
    assert read(anonymous, "/auth/me")["id"] == user["id"]
    assert actors["student"].get("/api/v1/operations/audit-logs").status_code == 403
    assert anonymous.post("/api/v1/demo/reset").status_code == 403


def test_cookie_session_revokes_and_rejects_untrusted_origin(actors):
    client = actors["student"]
    assert (
        client.post(
            "/api/v1/auth/logout", headers={"Origin": "https://untrusted.example"}
        ).status_code
        == 403
    )
    assert client.get("/api/v1/auth/me").status_code == 200
    cookie = client.cookies.get("campus_session")
    post(client, "/auth/logout")
    client.cookies.set("campus_session", cookie)
    assert client.get("/api/v1/auth/me").status_code == 401


def test_ownership_and_role_guards(actors):
    booking = reserve(actors["student"])["reservation"]
    assert (
        actors["student2"].get(f"/api/v1/reservations/vehicles/{booking['id']}").status_code == 403
    )
    assert (
        actors["student2"].post(f"/api/v1/reservations/vehicles/{booking['id']}/pickup").status_code
        == 403
    )
    assert (
        actors["student"]
        .patch(
            "/api/v1/mobility/vehicles/EV-004/maintenance",
            json={"status": "Maintenance", "reason": "test"},
        )
        .status_code
        == 403
    )
    assert (
        actors["operator"]
        .post(
            "/api/v1/reservations/vehicles",
            json={"vehicle_id": "EV-004", "end_time": booking["end_time"]},
        )
        .status_code
        == 403
    )


def test_real_password_adapter_is_salted_and_verifies():
    passwords = PBKDF2Passwords()
    first, second = passwords.hash("Campus@123"), passwords.hash("Campus@123")
    assert first != second and "Campus@123" not in first
    assert passwords.verify(first, "Campus@123") and not passwords.verify(first, "wrong")
    assert not passwords.verify("invalid", "Campus@123")
