"""Endorsement CRUD/search routes."""

from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, Header, Query, Request, Response
from pydantic import BaseModel, ConfigDict, Field, HttpUrl
from sqlalchemy.orm import Session

from yescue.db.engine import reserve_write
from yescue.api.deps import get_db, get_state, web_context
from yescue.api.serializers import endorse_result_json, endorsement_json
from yescue.api.state import AppState
from yescue.db.models import ObjectRow
from yescue.domain_errors import Conflict, InvalidArgument, NotFound
from yescue.endorsements import EndorsementService
from yescue.endorsements.query import search_endorsements
from yescue.identity.context import AccessContext

router = APIRouter(tags=["endorsements"])


class EndorseBody(BaseModel):
    model_config = ConfigDict(extra="forbid")

    idempotency_key: UUID
    expected_version: int = Field(ge=0)
    object_id: UUID | None = None
    url: HttpUrl | None = None
    dimensions: list[str] | None = None
    reason: str | None = Field(default=None, max_length=1000)


class RevokeBody(BaseModel):
    model_config = ConfigDict(extra="forbid")

    idempotency_key: UUID
    expected_version: int = Field(ge=1)


@router.post("/endorsements")
def create_endorsement(
    body: EndorseBody,
    request: Request,
    ctx: AccessContext = Depends(web_context),
    db: Session = Depends(get_db),
    state: AppState = Depends(get_state),
) -> dict[str, Any]:
    svc = EndorsementService(db)
    reserve_write(db)
    if body.object_id and not body.url:
        request.app.state.resolutions.materialize(db, str(ctx.owner_id), str(body.object_id))
    row, replayed = svc.upsert_human(
        ctx,
        object_id=body.object_id,
        url=str(body.url) if body.url else None,
        dimensions=body.dimensions,
        reason=body.reason,
        expected_version=body.expected_version,
        idempotency_key=body.idempotency_key,
    )
    if not replayed:
        state.bump_revision(db)
    return endorse_result_json(row, replayed=replayed)


@router.post("/endorsements/{endorsement_id}/revoke")
def revoke_endorsement(
    endorsement_id: UUID,
    body: RevokeBody,
    ctx: AccessContext = Depends(web_context),
    db: Session = Depends(get_db),
    state: AppState = Depends(get_state),
) -> dict[str, Any]:
    svc = EndorsementService(db)
    row, replayed = svc.revoke(
        ctx,
        endorsement_id=endorsement_id,
        expected_version=body.expected_version,
        idempotency_key=body.idempotency_key,
        require_approval=False,
    )
    if not replayed:
        state.bump_revision(db)
    return endorse_result_json(row, replayed=replayed)


@router.get("/endorsements/{endorsement_id}")
def get_endorsement(
    endorsement_id: UUID,
    ctx: AccessContext = Depends(web_context),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    svc = EndorsementService(db)
    row = svc.get(ctx, endorsement_id)
    obj = db.get(ObjectRow, row.object_id)
    if obj is None:
        raise NotFound("Object missing")
    return endorsement_json(row, obj)


@router.get("/endorsements")
def search_endorsements_route(
    ctx: AccessContext = Depends(web_context),
    db: Session = Depends(get_db),
    state: AppState = Depends(get_state),
    source_type: str | None = None,
    object_id: UUID | None = None,
    dimension: str | None = None,
    q: str | None = Query(default=None, min_length=1, max_length=200),
    status: str | None = "active",
    limit: int = Query(default=20, ge=1, le=100),
    cursor: str | None = None,
    from_: datetime | None = Query(default=None, alias="from"),
    to: datetime | None = None,
) -> dict[str, Any]:
    return search_endorsements(
        db,
        ctx,
        secret=state.security.secret.decode(),
        data_revision=state.get_revision(db),
        source_type=source_type,
        object_id=object_id,
        dimension=dimension,
        q=q,
        status=status,
        limit=limit,
        cursor=cursor,
        from_time=from_,
        to_time=to,
    )


@router.delete("/endorsements/{endorsement_id}", status_code=204)
def delete_endorsement(
    endorsement_id: UUID,
    ctx: AccessContext = Depends(web_context),
    db: Session = Depends(get_db),
    state: AppState = Depends(get_state),
    if_match: str | None = Header(default=None, alias="If-Match"),
) -> Response:
    if not if_match:
        raise InvalidArgument("If-Match required")
    version = int(if_match.strip().strip('"'))
    svc = EndorsementService(db)
    row = svc.get(ctx, endorsement_id)
    if row.version != version:
        raise Conflict("Stale endorsement version")
    svc.delete_endorsement(ctx, endorsement_id)
    state.bump_revision(db)
    return Response(status_code=204, headers={"Cache-Control": "no-store"})
