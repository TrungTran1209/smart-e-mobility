"""Role-Based Access Control (RBAC) and Actor Context for P4 Operations & Simulation."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Callable, Optional
from urllib.parse import unquote

from fastapi import Depends, Header, HTTPException, status


class ActorRole(str, Enum):
    ANONYMOUS = "ANONYMOUS"
    STUDENT = "STUDENT"
    OPERATOR = "OPERATOR"
    SUPERVISOR = "SUPERVISOR"
    EXTERNAL_SYSTEM = "EXTERNAL_SYSTEM"


ROLE_PERMISSIONS: dict[ActorRole, set[str]] = {
    ActorRole.ANONYMOUS: set(),
    ActorRole.STUDENT: {"mobility:read"},
    ActorRole.EXTERNAL_SYSTEM: {"incident:ingest"},
    ActorRole.OPERATOR: {
        "mobility:read",
        "mobility:write",
        "operations:read",
        "incident:read",
        "incident:write",
        "incident:ingest",
        "redistribution:read",
        "redistribution:write",
        "simulation:read",
        "simulation:run",
        "audit:read",
    },
    ActorRole.SUPERVISOR: {
        "mobility:read",
        "mobility:write",
        "operations:read",
        "incident:read",
        "incident:write",
        "incident:ingest",
        "incident:close",
        "redistribution:read",
        "redistribution:write",
        "redistribution:approve",
        "simulation:read",
        "simulation:run",
        "audit:read",
    },
}


@dataclass(frozen=True)
class ActorContext:
    actor_id: str
    actor_name: str
    role: ActorRole

    @property
    def permissions(self) -> set[str]:
        return ROLE_PERMISSIONS.get(self.role, set())

    def has_permission(self, permission: str) -> bool:
        return permission in self.permissions


def get_actor_context(
    x_actor_id: Optional[str] = Header(default=None, alias="X-Actor-Id"),
    x_actor_name: Optional[str] = Header(default=None, alias="X-Actor-Name"),
    x_actor_role: Optional[str] = Header(default=None, alias="X-Actor-Role"),
) -> ActorContext:
    """Resolve authenticated actor from request headers (MVP RBAC contract)."""
    raw_role = (x_actor_role or "ANONYMOUS").strip().upper()
    if raw_role in {"NONE", "UNAUTHENTICATED", "ANONYMOUS"}:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required to access protected resources.",
        )

    try:
        role = ActorRole(raw_role)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Unknown actor role '{raw_role}'.",
        ) from exc

    default_id = (
        "SUP-01"
        if role == ActorRole.SUPERVISOR
        else "OP-01"
        if role == ActorRole.OPERATOR
        else "STU-01"
        if role == ActorRole.STUDENT
        else "SYS-EXT"
    )
    default_name = (
        "Operations Supervisor"
        if role == ActorRole.SUPERVISOR
        else "Station Operator 01"
        if role == ActorRole.OPERATOR
        else "Campus Student"
        if role == ActorRole.STUDENT
        else "External Event Producer"
    )
    return ActorContext(
        actor_id=(x_actor_id or default_id).strip(),
        actor_name=unquote(x_actor_name or default_name).strip(),
        role=role,
    )


def require_permission(permission: str) -> Callable[[ActorContext], ActorContext]:
    """Dependency factory enforcing server-side permission checks."""

    def _checker(actor: ActorContext = Depends(get_actor_context)) -> ActorContext:
        if not actor.has_permission(permission):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=(
                    f"Permission denied: role '{actor.role.value}' lacks required "
                    f"permission '{permission}'."
                ),
            )
        return actor

    return _checker

