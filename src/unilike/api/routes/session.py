"""Pairing and session routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request, Response
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from unilike.api.deps import get_db, get_state, require_session
from unilike.api.security import COOKIE_NAME, SessionData
from unilike.api.state import AppState
from unilike.identity.service import IdentityService

router = APIRouter(tags=["session"])


class PairBody(BaseModel):
    model_config = ConfigDict(extra="forbid")

    code: str = Field(min_length=1, max_length=128)


@router.post("/session")
def create_session(
    body: PairBody,
    response: Response,
    request: Request,
    state: AppState = Depends(get_state),
    db: Session = Depends(get_db),
) -> dict:
    state.security.assert_local_request(
        host=request.headers.get("host"),
        origin=request.headers.get("origin"),
        write=True,
    )
    owner = IdentityService(db).get_local_owner()
    revision = state.get_revision(db)
    session = state.security.exchange_pairing_code(
        body.code, owner_id=owner.id, data_revision=revision
    )
    token = state.security.sign_session(session)
    response.set_cookie(
        COOKIE_NAME,
        token,
        httponly=True,
        samesite="strict",
        secure=False,
        max_age=12 * 3600,
        path="/",
    )
    response.headers["Cache-Control"] = "no-store"
    return {"csrf_token": session.csrf_token, "expires_at": session.expires_at}


@router.delete("/session", status_code=204)
def delete_session(
    response: Response,
    _session: SessionData = Depends(require_session),
) -> Response:
    response.delete_cookie(COOKIE_NAME, path="/")
    response.status_code = 204
    return response
