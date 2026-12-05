"""Authentication and transaction helpers used by module routers."""

from typing import Annotated
from fastapi import Depends, Request
from backend.reservation.models import User
from backend.shared.campus import CampusApplication
from backend.shared.common import get, owner

COOKIE = "campus_session"


def campus(request: Request):
    return request.app.state.campus


def actor(request: Request):
    return campus(request).auth.authenticate(request.cookies.get(COOKIE))


Actor = Annotated[User, Depends(actor)]
Ctx = Annotated[CampusApplication, Depends(campus)]


def read(ctx, fn):
    with ctx.db.read() as tx:
        return {"data": fn(tx)}


def write(ctx, fn):
    return {"data": ctx.command(fn)}


def owned(tx, user, kind, entity_id):
    row = get(tx, kind, entity_id)
    owner(user, row.student_id)
    return row


def own_list(tx, user, kind, **filters):
    return tx.repo(kind).list(
        **filters, **({"student_id": user.id} if user.role == "STUDENT" else {})
    )
