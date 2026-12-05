"""P2: real accounts and revocable sessions; no client-selected roles."""

import hashlib
import re
import secrets
from datetime import timedelta
from backend.reservation.models import User, AuthSession
from backend.shared.rules import require, iso, utcnow, parse
from backend.shared.common import new_id, audit


def public_user(user):
    return {
        "id": user.id,
        "name": user.name,
        "email": user.email,
        "student_number": user.student_number,
        "role": user.role,
    }


class AuthService:
    def __init__(self, context, passwords):
        self.ctx, self.passwords = context, passwords

    def register(self, tx, email, student_number, name, password):
        email, student_number, name = email.strip().lower(), student_number.strip(), name.strip()
        require(
            bool(re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email)),
            "Email chưa hợp lệ.",
            "VALIDATION_ERROR",
            422,
        )
        require(
            bool(re.fullmatch(r"[0-9]{6,12}", student_number)),
            "MSSV cần có từ 6 đến 12 chữ số.",
            "VALIDATION_ERROR",
            422,
        )
        require(
            2 <= len(name) <= 100 and 8 <= len(password) <= 128,
            "Tên cần ít nhất 2 ký tự; mật khẩu từ 8 đến 128 ký tự.",
            "VALIDATION_ERROR",
            422,
        )
        require(
            not tx.repo(User).list(email=email)
            and not tx.repo(User).list(student_number=student_number),
            "Email hoặc MSSV đã được sử dụng.",
            "RESOURCE_CONFLICT",
        )
        user = User(new_id("STU"), email, student_number, name, self.passwords.hash(password))
        tx.repo(User).add(user)
        audit(tx, user, "ACCOUNT_REGISTERED", user, after=public_user(user))
        return public_user(user)

    def login(self, tx, identifier, password):
        identifier = identifier.strip().lower()
        users = tx.repo(User).list(email=identifier) or tx.repo(User).list(
            student_number=identifier
        )
        # Always perform password verification, including for an unknown account.
        encoded = users[0].password_hash if users else self.ctx.dummy_password_hash
        valid = self.passwords.verify(encoded, password)
        require(
            bool(users) and valid and users[0].active,
            "Thông tin đăng nhập chưa đúng.",
            "UNAUTHENTICATED",
            401,
        )
        user = users[0]
        token = secrets.token_urlsafe(32)
        session_id = hashlib.sha256(token.encode()).hexdigest()
        now = utcnow()
        tx.repo(AuthSession).add(
            AuthSession(session_id, user.id, iso(now + timedelta(hours=12)), iso(now))
        )
        audit(tx, user, "LOGIN", user, after=public_user(user))
        return {"user": public_user(user), "token": token}

    def authenticate(self, token):
        require(bool(token), "Vui lòng đăng nhập để tiếp tục.", "UNAUTHENTICATED", 401)
        session_id = hashlib.sha256(token.encode()).hexdigest()
        with self.ctx.db.read() as tx:
            session = tx.repo(AuthSession).get(session_id)
            require(
                session is not None and parse(session.expires_at) > utcnow(),
                "Phiên đăng nhập đã hết hạn.",
                "UNAUTHENTICATED",
                401,
            )
            user = tx.repo(User).get(session.user_id)
            require(
                user is not None and user.active,
                "Tài khoản không khả dụng.",
                "UNAUTHENTICATED",
                401,
            )
            return user

    def logout(self, tx, actor, token):
        if token:
            tx.repo(AuthSession).remove(hashlib.sha256(token.encode()).hexdigest())
        audit(tx, actor, "LOGOUT", actor, after=public_user(actor))
        return {"logged_out": True}
