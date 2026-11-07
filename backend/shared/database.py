"""SQLAlchemy 2.0 database setup supporting PostgreSQL (DATABASE_URL) with local SQLite fallback."""

from __future__ import annotations

from collections.abc import Generator
from typing import Any

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker
from sqlalchemy.pool import StaticPool

from config.settings import settings


class Base(DeclarativeBase):
    """Declarative base for P4 persistence entities."""


def build_engine(database_url: str) -> Engine:
    """Create a SQLAlchemy engine for PostgreSQL or SQLite with automatic SQLite fallback."""
    connect_args: dict[str, Any] = {}
    engine_kwargs: dict[str, Any] = {"future": True}

    if database_url.startswith("sqlite"):
        connect_args["check_same_thread"] = False
        if database_url in {"sqlite://", "sqlite:///:memory:"}:
            engine_kwargs["poolclass"] = StaticPool
        return create_engine(database_url, connect_args=connect_args, **engine_kwargs)

    try:
        engine_kwargs["pool_pre_ping"] = True
        return create_engine(database_url, connect_args=connect_args, **engine_kwargs)
    except (ModuleNotFoundError, ImportError, Exception) as exc:
        from config.settings import DEFAULT_SQLITE_PATH
        fallback_url = f"sqlite:///{DEFAULT_SQLITE_PATH.as_posix()}"
        print(
            f"[Database Notice] Không thể tải driver hoặc kết nối '{database_url}' ({exc}). "
            f"Tự động chuyển sang SQLite fallback tại: {fallback_url}"
        )
        connect_args["check_same_thread"] = False
        return create_engine(fallback_url, connect_args=connect_args, future=True)


engine: Engine = build_engine(settings.database_url)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)


def reconfigure_database(database_url: str) -> Engine:
    """Rebind the module engine and session factory (used by test fixtures)."""
    global engine
    engine = build_engine(database_url)
    SessionLocal.configure(bind=engine)
    return engine


def init_db() -> None:
    """Ensure all P4 tables exist in the configured database."""
    # Import ORM models so metadata is populated before create_all
    from backend.operations import orm_models as _ops_models  # noqa: F401
    from backend.simulation import orm_models as _sim_models  # noqa: F401

    Base.metadata.create_all(bind=engine)


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency yielding a transactional SQLAlchemy session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

