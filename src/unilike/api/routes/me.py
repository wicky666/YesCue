"""Export and clear-self routes."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy.orm import Session

from unilike.api.deps import get_db, get_state, require_session, web_context
from unilike.api.security import CONFIRM_HEADER, COOKIE_NAME, SessionData
from unilike.api.state import AppState
from unilike.endorsements import EndorsementService
from unilike.identity.context import AccessContext

router = APIRouter(tags=["me"])


@router.post("/me/export")
def export_me(
    ctx: AccessContext = Depends(web_context),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    snap = EndorsementService(db).export_owner(ctx)
    payload = snap.payload
    payload["schema_version"] = "unilike-export-v1"
    return payload


@router.delete("/me", status_code=204)
def clear_me(
    request: Request,
    response: Response,
    session: SessionData = Depends(require_session),
    ctx: AccessContext = Depends(web_context),
    db: Session = Depends(get_db),
    state: AppState = Depends(get_state),
) -> Response:
    state.security.assert_confirm_code(request.headers.get(CONFIRM_HEADER))
    EndorsementService(db).clear_owner_database(
        ctx, database_path=state.database_path, confirm=True
    )
    response.delete_cookie(COOKIE_NAME, path="/")
    # Recreate empty DB + security for subsequent requests requires app restart in P1.
    return Response(status_code=204, headers={"Cache-Control": "no-store"})
