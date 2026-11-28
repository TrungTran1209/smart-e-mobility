import threading
import uuid
from contextlib import contextmanager
from backend.shared.models import Audit
from backend.reservation.models import User
from backend.shared.rules import data, iso, require


def new_id(prefix: str) -> str:
    return f"{prefix}-{uuid.uuid4().hex[:16]}"


def get(tx, kind, entity_id):
    value = tx.repo(kind).get(entity_id)
    require(value is not None, "Không tìm thấy bản ghi.", "NOT_FOUND", 404, id=entity_id)
    return value


def staff(actor: User, supervisor: bool = False):
    require(
        actor.role in ({"SUPERVISOR"} if supervisor else {"OPERATOR", "SUPERVISOR"}),
        "Bạn không có quyền thực hiện thao tác này.",
        "FORBIDDEN",
        403,
    )


def owner(actor: User, student_id: str):
    require(
        actor.id == student_id or actor.role in {"OPERATOR", "SUPERVISOR"},
        "Bản ghi thuộc người dùng khác.",
        "FORBIDDEN",
        403,
    )


def student(actor: User):
    require(actor.role == "STUDENT", "Thao tác này dành cho sinh viên.", "FORBIDDEN", 403)


def audit(tx, actor, action, entity, before=None, after=None):
    tx.repo(Audit).add(
        Audit(
            new_id("AUD"),
            iso(tx.now),
            actor.id if actor else "SYSTEM",
            action,
            type(entity).__name__,
            entity.id,
            data(before),
            data(after) if after is not None else data(entity),
        )
    )


class DemoCoordinator:
    """One-process lab gate. It never serializes the two internal Race workers."""

    def __init__(self):
        self.condition = threading.Condition()
        self.lab = False
        self.active = 0

    @contextmanager
    def command(self, internal: bool = False):
        with self.condition:
            require(
                not self.lab or internal,
                "Demo Lab đang xử lý. Vui lòng thử lại sau.",
                "DEMO_BUSY",
                503,
            )
            self.active += 1
        try:
            yield
        finally:
            with self.condition:
                self.active -= 1
                self.condition.notify_all()

    @contextmanager
    def exclusive(self):
        with self.condition:
            require(not self.lab, "Một thí nghiệm khác đang chạy.", "DEMO_BUSY", 503)
            self.lab = True
            if not self.condition.wait_for(lambda: self.active == 0, timeout=20):
                self.lab = False
                require(False, "Đang chờ giao dịch hoàn tất. Vui lòng thử lại.", "DEMO_BUSY", 503)
        try:
            yield
        finally:
            with self.condition:
                self.lab = False
                self.condition.notify_all()
