"""Compose modules, database adapter, worker and the frontend static build."""

import asyncio
import os
from contextlib import asynccontextmanager, suppress
from pathlib import Path
from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, FileResponse
from sqlalchemy.exc import SQLAlchemyError
from backend.shared.rules import DomainError, iso, require
from backend.shared.campus import CampusApplication, CampusSettings
from backend.shared.persistence import SQLAlchemyTransactionManager
from backend.shared.passwords import PBKDF2Passwords
from backend.shared.http import Ctx
from backend.mobility.router import router as mobility_router
from backend.reservation.router import router as reservation_router
from backend.charging.router import router as charging_router
from backend.operations.router import router as operations_router
from backend.simulation.router import router as simulation_router
from backend.shared.demo_router import router as demo_router

ROOT = Path(__file__).resolve().parents[1]


def create_app(database_url=None, worker_enabled=None, demo_enabled=None):
    url = database_url or os.getenv(
        "DATABASE_URL", "sqlite:///" + (ROOT / "database/campus.sqlite").as_posix()
    )
    settings = CampusSettings(
        demo_enabled=(
            demo_enabled
            if demo_enabled is not None
            else os.getenv("DEMO_LAB_ENABLED", "true").lower() == "true"
        ),
        worker_enabled=(
            worker_enabled
            if worker_enabled is not None
            else os.getenv("CAMPUS_WORKER_ENABLED", "true").lower() == "true"
        ),
    )

    @asynccontextmanager
    async def lifespan(app):
        db = SQLAlchemyTransactionManager(url)
        db.initialize()
        campus = CampusApplication(db, PBKDF2Passwords(), settings)
        campus.initialize()
        app.state.campus = campus

        async def timer():
            while True:
                await asyncio.sleep(5)
                try:
                    await asyncio.to_thread(campus.command, lambda tx: None)
                except DomainError as exc:
                    if exc.code != "DEMO_BUSY":
                        app.state.worker_error = exc.message
                except Exception as exc:
                    app.state.worker_error = type(exc).__name__

        task = asyncio.create_task(timer()) if settings.worker_enabled else None
        try:
            yield
        finally:
            if task:
                task.cancel()
                with suppress(asyncio.CancelledError):
                    await task
            db.engine.dispose()

    app = FastAPI(title="Campus Move · Smart E-Mobility Hub", version="2.0.0", lifespan=lifespan)
    origins = {
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:4173",
        "http://127.0.0.1:4173",
        "http://localhost:8000",
        "http://127.0.0.1:8000",
    }
    origins.update(s.strip() for s in os.getenv("ALLOWED_ORIGINS", "").split(",") if s.strip())
    app.add_middleware(
        CORSMiddleware,
        allow_origins=sorted(origins),
        allow_credentials=True,
        allow_methods=["GET", "POST", "PATCH", "OPTIONS"],
        allow_headers=["Content-Type"],
    )

    @app.middleware("http")
    async def origin_guard(request, call_next):
        origin = request.headers.get("origin")
        if (
            request.method in {"POST", "PATCH", "DELETE", "PUT"}
            and origin
            and origin not in origins
            and origin != str(request.base_url).rstrip("/")
        ):
            return JSONResponse(
                {
                    "error": {
                        "code": "FORBIDDEN",
                        "message": "Nguồn gửi yêu cầu không được chấp nhận.",
                        "details": {},
                    }
                },
                status_code=403,
            )
        return await call_next(request)

    @app.exception_handler(DomainError)
    async def business_error(_request, exc):
        return JSONResponse(
            {"error": {"code": exc.code, "message": exc.message, "details": exc.details}},
            status_code=exc.status,
        )

    @app.exception_handler(RequestValidationError)
    async def validation_error(_request, exc):
        return JSONResponse(
            {
                "error": {
                    "code": "VALIDATION_ERROR",
                    "message": "Vui lòng kiểm tra thông tin đã nhập.",
                    "details": {
                        "fields": [
                            {"field": ".".join(str(v) for v in e["loc"]), "message": e["msg"]}
                            for e in exc.errors()
                        ]
                    },
                }
            },
            status_code=422,
        )

    @app.exception_handler(SQLAlchemyError)
    async def database_error(_request, _exc):
        return JSONResponse(
            {
                "error": {
                    "code": "SOURCE_UNAVAILABLE",
                    "message": "Chưa đọc được dữ liệu. Vui lòng thử lại.",
                    "details": {},
                }
            },
            status_code=503,
        )

    @app.get("/health")
    def health(ctx: Ctx):
        with ctx.db.read() as tx:
            return {
                "status": "ok",
                "campus_time": iso(tx.now),
                "demo_enabled": settings.demo_enabled,
                "modules": [
                    "auth",
                    "mobility",
                    "reservation",
                    "charging",
                    "operations",
                    "simulation",
                ],
                "worker_error": getattr(app.state, "worker_error", None),
            }

    app.include_router(reservation_router)

    app.include_router(mobility_router)

    app.include_router(charging_router)

    app.include_router(operations_router)

    app.include_router(simulation_router)

    app.include_router(demo_router)

    @app.get("/{path:path}", include_in_schema=False)
    def frontend(path: str):
        require(not path.startswith("api/"), "Endpoint không tồn tại.", "NOT_FOUND", 404)
        dist = ROOT / "frontend/dist"
        candidate = (dist / path).resolve()
        if candidate.is_relative_to(dist.resolve()) and candidate.is_file():
            return FileResponse(candidate)
        if (dist / "index.html").exists():
            return FileResponse(
                dist / "index.html",
                headers={"Cache-Control": "no-store, no-cache, must-revalidate"},
            )
        return JSONResponse(
            {"message": "Frontend chưa build. Xem RUN_AND_DEMO.md hoặc chạy Vite ở cổng 5173."},
            status_code=503,
        )

    return app
