"""Write-request approval routes."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from unilike.api.deps import get_db, web_context
from unilike.db.models import WriteRequest
from unilike.domain_errors import Conflict, InvalidArgument, NotFound
from unilike.endorsements.queue import WriteRequestService
from unilike.identity.context import AccessContext
from unilike.timeutil import ensure_utc, utcnow

router = APIRouter(tags=["approvals"])


class DecisionBody(BaseModel):
    model_config = ConfigDict(extra="forbid")

    decision: str = Field(pattern="^(approve|deny)$")


def _request_id(row: WriteRequest) -> str:
    return f"{row.operation}:{row.key}"


@router.get("/approvals")
def list_approvals(
    ctx: AccessContext = Depends(web_context),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    WriteRequestService(db).expire_pending()
    rows = list(
        db.scalars(
            select(WriteRequest).where(
                WriteRequest.owner_id == str(ctx.owner_id),
                WriteRequest.state == "pending",
            )
        )
    )
    items = []
    for row in rows:
        if ensure_utc(row.expires_at) <= utcnow():
            continue
        payload = row.pending_payload or {}
        items.append(
            {
                "request_id": _request_id(row),
                "client_id": row.writer_id,
                "operation": row.operation,
                "target": row.target_id,
                "before": None,
                "after": payload,
                "expires_at": row.expires_at.isoformat().replace("+00:00", "Z"),
            }
        )
    return {"items": items}


@router.post("/approvals/{request_id}")
def decide_approval(
    request_id: str,
    body: DecisionBody,
    ctx: AccessContext = Depends(web_context),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    if ":" not in request_id:
        raise InvalidArgument("Invalid approval id")
    operation, key = request_id.split(":", 1)
    # Find pending row for this owner matching operation/key
    row = db.scalars(
        select(WriteRequest).where(
            WriteRequest.owner_id == str(ctx.owner_id),
            WriteRequest.operation == operation,
            WriteRequest.key == key,
        )
    ).first()
    if row is None:
        raise NotFound("Approval not found")
    svc = WriteRequestService(db)
    if body.decision == "approve":
        if row.state == "approved":
            return {"state": "approved"}
        if row.state != "pending":
            raise Conflict(f"Request is {row.state}")
        svc.approve(
            owner_id=row.owner_id,
            writer_id=row.writer_id,
            operation=row.operation,
            key=row.key,
        )
        return {"state": "approved"}
    if row.state == "rejected":
        return {"state": "rejected"}
    if row.state != "pending":
        raise Conflict(f"Request is {row.state}")
    svc.reject(
        owner_id=row.owner_id,
        writer_id=row.writer_id,
        operation=row.operation,
        key=row.key,
    )
    return {"state": "rejected"}
