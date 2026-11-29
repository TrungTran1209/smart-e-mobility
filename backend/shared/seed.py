"""Idempotent campus fixture. Reset calls this inside the same outer transaction."""

from backend.shared.models import Clock
from backend.mobility.models import Hub, Space, Vehicle
from backend.charging.models import Point
from backend.reservation.models import PrivateVehicle, User


DEMO_PASSWORD = "Campus@123"
DEMO_USERS = (
    ("STU-01", "student@campus.demo", "2210001", "Nguyễn Minh Anh", "STUDENT"),
    ("STU-02", "student2@campus.demo", "2210002", "Trần Bảo Ngọc", "STUDENT"),
    ("STU-03", "student3@campus.demo", "2210003", "Lê Gia Huy", "STUDENT"),
    ("OP-01", "operator@campus.demo", "OP001", "Điều hành viên", "OPERATOR"),
    ("OP-02", "operator2@campus.demo", "OP002", "Phạm Quốc Hưng", "OPERATOR"),
    ("OP-03", "operator3@campus.demo", "OP003", "Võ Thanh Thảo", "OPERATOR"),
    ("SUP-01", "supervisor@campus.demo", "SUP001", "Giám sát viên", "SUPERVISOR"),
    ("SUP-02", "supervisor2@campus.demo", "SUP002", "Đặng Hoàng Nam", "SUPERVISOR"),
    ("SUP-03", "supervisor3@campus.demo", "SUP003", "Huỳnh Minh Tú", "SUPERVISOR"),
)


def seed_accounts(tx, passwords):
    for uid, email, number, name, role in DEMO_USERS:
        if tx.repo(User).get(uid) is None:
            tx.repo(User).add(User(uid, email, number, name, passwords.hash(DEMO_PASSWORD), role))
    if tx.repo(Clock).get("campus") is None:
        tx.repo(Clock).add(Clock())


def seed_campus(tx):
    if tx.repo(Hub).list():
        return
    hubs = [
        Hub(
            "HUB_METRO",
            "Ga Metro ĐHQG",
            "Cổng Đông · Tuyến Metro số 1",
            10.8812,
            106.8010,
            True,
            6,
            2,
        ),
        Hub("HUB_LIBRARY", "Thư viện Trung tâm", "Khu học thuật · ĐHQG-HCM", 10.8758, 106.8004),
        Hub("HUB_DORM_A", "Ký túc xá khu A", "Khu lưu trú sinh viên", 10.8845, 106.7821),
        Hub("HUB_CAMPUS_EAST", "Campus phía Đông", "Khu giảng đường phía Đông", 10.8803, 106.8054),
        Hub("HUB_DORM_B", "Ký túc xá khu B", "Đường Tô Vĩnh Diện · ĐHQG-HCM", 10.8827, 106.7892, True, 4, 2),
        Hub("HUB_CNTT", "ĐH Công nghệ Thông tin", "Khu phố 6 · Phường Linh Trung", 10.8700, 106.8030, True, 3, 2),
        Hub("HUB_NVH", "Nhà Văn hóa Sinh viên", "Quảng trường Trung tâm · ĐHQG-HCM", 10.8778, 106.7948, True, 3, 2),
        Hub("HUB_Q10_BK", "ĐH Bách Khoa · Cơ sở 1", "268 Lý Thường Kiệt · Quận 10", 10.7721, 106.6579, True, 5, 2),
        Hub("HUB_Q10_VHM", "Vạn Hạnh Mall · Sư Vạn Hạnh", "11 Sư Vạn Hạnh · Quận 10", 10.7707, 106.6699, True, 4, 2),
        Hub("HUB_Q10_PT", "Nhà Thi đấu Phú Thọ", "1 Lữ Gia · Quận 10", 10.7678, 106.6572, True, 3, 2),
        Hub("HUB_Q10_TT", "Công viên Hồ Kỳ Hòa · Thành Thái", "527 Sư Vạn Hạnh · Quận 10", 10.7736, 106.6656, True, 3, 2),
        Hub(
            "HUB_SERVICE", "Trạm dịch vụ", "Đang bảo dưỡng hạ tầng", 10.8732, 106.7989, False, 0, 0
        ),
    ]
    prefixes = ["MET", "LIB", "DORM", "EAST", "DRB", "UIT", "NVH", "Q10BK", "Q10VH", "Q10PT", "Q10TT", "SVC"]
    for hub, prefix in zip(hubs, prefixes):
        tx.repo(Hub).add(hub)
        for n in range(1, 7 if hub.active else 2):
            tx.repo(Space).add(Space(f"PS-{prefix}-{n:02}", hub.id))
    vehicles = [
        ("MET", [80, 20, 55]),
        ("LIB", [90]),
        ("DORM", [90, 70, 60, 50]),
        ("EAST", [90, 80, 70, 60]),
        ("DRB", [88, 64, 42]),
        ("UIT", [95, 76]),
        ("NVH", [84, 52]),
        ("Q10BK", [94, 81, 66]),
        ("Q10VH", [89, 73]),
        ("Q10PT", [77, 58]),
        ("Q10TT", [91, 62]),
    ]
    counter = 1
    for prefix, batteries in vehicles:
        hub = hubs[prefixes.index(prefix)]
        for n, battery in enumerate(batteries, 1):
            vid, sid = f"EV-{counter:03}", f"PS-{prefix}-{n:02}"
            tx.repo(Vehicle).add(
                Vehicle(vid, "MOTORBIKE" if counter % 3 == 0 else "BIKE", hub.id, sid, battery)
            )
            space = tx.repo(Space).get(sid)
            space.status, space.vehicle_kind, space.vehicle_id = "Occupied", "SHARED", vid
            tx.repo(Space).save(space)
            counter += 1
    for pid, hub_id, status in [
        ("CP-MET-01", "HUB_METRO", "Available"),
        ("CP-MET-02", "HUB_METRO", "Available"),
        ("CP-LIB-01", "HUB_LIBRARY", "Faulty"),
        ("CP-DORM-01", "HUB_DORM_A", "Available"),
        ("CP-DRB-01", "HUB_DORM_B", "Available"),
        ("CP-UIT-01", "HUB_CNTT", "Available"),
        ("CP-NVH-01", "HUB_NVH", "Available"),
        ("CP-Q10BK-01", "HUB_Q10_BK", "Available"),
        ("CP-Q10VH-01", "HUB_Q10_VHM", "Available"),
        ("CP-Q10PT-01", "HUB_Q10_PT", "Available"),
        ("CP-Q10TT-01", "HUB_Q10_TT", "Available"),
    ]:
        tx.repo(Point).add(Point(pid, hub_id, status))
    for pid, student_id, label, battery in [
        ("PEV-001", "STU-01", "Xe cá nhân của Minh Anh", 40),
        ("PEV-002", "STU-02", "Xe cá nhân của Bảo Ngọc", 30),
    ]:
        tx.repo(PrivateVehicle).add(PrivateVehicle(pid, student_id, label, battery))
