"""FastAPI dependencies."""

from __future__ import annotations

from collections.abc import Iterator
from uuid import UUID, uuid4

from fastapi import Depends, Request
from sqlalchemy.orm import Session

from unilike.api.security import COOKIE_NAME, CSRF_HEADER, SessionData
from unilike.api.state import AppState
from unilike.domain_errors import Unauthenticated
from unilike.identity.context import AccessContext, Scope


def get_state(request: Request) -> AppState:
    return request.app.state.unilike  # type: ignore[attr-defined]


def get_db(request: Request) -> Iterator[Session]:
    state = get_state(request)
    session = state.session_factory()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def get_request_id(request: Request) -> str:
    return getattr(request.state, "request_id", str(uuid4()))


def require_session(
    request: Request,
    state: AppState = Depends(get_state),
) -> SessionData:
    write = request.method.upper() not in {"GET", "HEAD", "OPTIONS"}
    state.security.assert_local_request(
        host=request.headers.get("host"),
        origin=request.headers.get("origin"),
        write=write,
    )
    token = request.cookies.get(COOKIE_NAME)
    session = state.security.decode_session(token)
    if write:
        state.security.assert_csrf(session, request.headers.get(CSRF_HEADER))
    return session


def web_context(session_data: SessionData = Depends(require_session)) -> AccessContext:
    owner = UUID(session_data.owner_id)
    return AccessContext(
        owner_id=owner,
        actor_id=owner,
        writer_id=owner,
        scopes=frozenset({Scope.READ.value, Scope.REQUEST_WRITE.value}),
        kind="web",
    )
