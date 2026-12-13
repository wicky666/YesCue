"""FastAPI application factory."""

from __future__ import annotations

from pathlib import Path
from uuid import uuid4

from fastapi import FastAPI, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from yescue import __version__
from yescue.api.http_errors import (
    domain_error_handler,
    error_response,
    invalid_cursor_handler,
)
from yescue.api.cursors import InvalidCursor
from yescue.api.logging_utils import configure_api_logging
from yescue.api.routes import feedback, resolution
from yescue.api.routes import approvals as approvals_routes
from yescue.api.routes import clients as clients_routes
from yescue.api.routes import discover as discover_routes
from yescue.api.routes import endorsements as endorsements_routes
from yescue.api.routes import graph as graph_routes
from yescue.api.routes import github_import as github_import_routes
from yescue.api.routes import me as me_routes
from yescue.api.routes import peers as peers_routes
from yescue.api.routes import profile as profile_routes
from yescue.api.routes import session as session_routes

from yescue.api.state import AppState, build_security
from yescue.db.engine import create_session_factory, make_engine
from yescue.db.migrate import upgrade_head
from yescue.db.seeds import seed_dimensions
from yescue.domain_errors import DomainError
from yescue.errors import ErrorCode
from yescue.identity import bootstrap_owner
from yescue.paths import resolve_database_path


def create_app(
    *,
    database_path: Path | None = None,
    web_origin: str = "http://127.0.0.1:3000",
) -> FastAPI:
    db_path = resolve_database_path(override=database_path)
    upgrade_head(database_path=db_path)
    engine = make_engine(db_path)
    factory = create_session_factory(engine)
    session = factory()
    try:
        from sqlalchemy import update
        from yescue.db.models import ImportRun
        from yescue.timeutil import utcnow
        # The loopback API is a single process. Do not recover jobs in MCP.
        session.execute(update(ImportRun).where(ImportRun.status.in_(("queued", "running")))
                        .values(status="interrupted", finished_at=utcnow()))
        bootstrap_owner(session)
        seed_dimensions(session)
        security = build_security(session)
        session.commit()
    finally:
        session.close()

    app = FastAPI(
        title="YesCue Local API",
        version=__version__,
        docs_url="/docs",
        redoc_url=None,
    )
    state = AppState(
        engine=engine,
        session_factory=factory,
        security=security,
        database_path=db_path,
        web_origin=web_origin,
    )
    app.state.yescue = state  # type: ignore[attr-defined]
    app.state.resolutions = resolution.Resolutions()
    logger = configure_api_logging()

    @app.middleware("http")
    async def add_security_headers(request: Request, call_next):
        request_id = str(uuid4())
        request.state.request_id = request_id
        response: Response = await call_next(request)
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Request-Id"] = request_id
        logger.info(
            "request_id=%s method=%s path=%s status=%s",
            request_id,
            request.method,
            request.url.path,
            response.status_code,
        )

        return response

    app.add_exception_handler(DomainError, domain_error_handler)
    app.add_exception_handler(InvalidCursor, invalid_cursor_handler)

    @app.exception_handler(RequestValidationError)
    async def validation_handler(request: Request, exc: RequestValidationError):
        return error_response(
            ErrorCode.INVALID_ARGUMENT,
            "Invalid request",
            request_id=getattr(request.state, "request_id", None),
        )

    for module in (
        session_routes,
        resolution,
        feedback,
        endorsements_routes,
        profile_routes,
        discover_routes,
        graph_routes,
        peers_routes,
        clients_routes,
        approvals_routes,
        github_import_routes,
        me_routes,
    ):
        app.include_router(module.router, prefix="/v1")


    @app.get("/healthz")
    def healthz() -> dict[str, str]:
        return {"status": "ok", "version": __version__}

    # Expose current pairing code on stderr-style attribute for local UX / tests.
    app.state.pairing_code = security.pairing.code  # type: ignore[attr-defined]
    app.state.confirm_code = security.confirm_code  # type: ignore[attr-defined]
    return app
