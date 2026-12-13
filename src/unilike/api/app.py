"""FastAPI application factory."""

from __future__ import annotations

from pathlib import Path
from uuid import uuid4

from fastapi import FastAPI, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from unilike import __version__
from unilike.api.http_errors import (
    domain_error_handler,
    error_response,
    invalid_cursor_handler,
)
from unilike.api.cursors import InvalidCursor
from unilike.api.logging_utils import configure_api_logging
from unilike.api.routes import approvals as approvals_routes
from unilike.api.routes import clients as clients_routes
from unilike.api.routes import discover as discover_routes
from unilike.api.routes import endorsements as endorsements_routes
from unilike.api.routes import graph as graph_routes
from unilike.api.routes import github_import as github_import_routes
from unilike.api.routes import me as me_routes
from unilike.api.routes import peers as peers_routes
from unilike.api.routes import profile as profile_routes
from unilike.api.routes import session as session_routes

from unilike.api.state import AppState, build_security
from unilike.db.engine import create_session_factory, make_engine
from unilike.db.migrate import upgrade_head
from unilike.db.seeds import seed_dimensions
from unilike.domain_errors import DomainError
from unilike.errors import ErrorCode
from unilike.identity import bootstrap_owner
from unilike.paths import resolve_database_path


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
        bootstrap_owner(session)
        seed_dimensions(session)
        security = build_security(session)
        session.commit()
    finally:
        session.close()

    app = FastAPI(
        title="UniLike Local API",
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
    app.state.unilike = state  # type: ignore[attr-defined]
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
