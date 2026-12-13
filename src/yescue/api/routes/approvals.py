"""Write-request approval routes."""

from __future__ import annotations

from typing import Any


from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from yescue.api.deps import get_db, web_context
from yescue.db.engine import reserve_write
from yescue.db.models import Credential, Endorsement, Identity, ObjectRow, WriteRequest
from yescue.domain_errors import Conflict, InvalidArgument, NotFound
from yescue.endorsements.queue import WriteRequestService
from yescue.identity.context import AccessContext
from yescue.timeutil import ensure_utc, utcnow

router = APIRouter(tags=["approvals"])


class DecisionBody(BaseModel):
    model_config = ConfigDict(extra="forbid")

    decision: str = Field(pattern="^(approve|deny)$")


def _request_id(row: WriteRequest) -> str:
    return f"{row.writer_id}:{row.operation}:{row.key}"


@router.get("/approvals")
def list_approvals(
    ctx: AccessContext = Depends(web_context),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    reserve_write(db)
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
        writer = db.get(Identity, row.writer_id)
        oid = row.target_id
        if not oid and payload.get("url"):
            oid = db.scalar(select(ObjectRow.id).where(ObjectRow.url == payload["url"]))
        previous = db.scalar(select(Endorsement).where(
            Endorsement.owner_id == row.owner_id, Endorsement.writer_id == row.writer_id,
            Endorsement.id == row.target_id if row.operation == "revoke"
            else Endorsement.object_id == oid))
        target = db.get(ObjectRow, previous.object_id if previous else row.target_id) if previous or row.target_id else None
        items.append(
            {
                "request_id": _request_id(row),
                "client_id": row.writer_id,
                "operation": row.operation,
                "target": row.target_id,
                "client_name": writer.provider_subject.removeprefix("mcp:").rsplit(":", 1)[0] if writer else "Unknown",
                "target_url": target.url if target else payload.get("url"),
                "before": {"reason": previous.reason, "version": previous.version,
                           "dimensions": [v.dimension_key for v in previous.values]} if previous else None,
                "after": payload,
                "expires_at": row.expires_at.isoformat().replace("+00:00", "Z"),
            }
        )
    recent = db.scalars(select(WriteRequest).where(
        WriteRequest.owner_id == str(ctx.owner_id), WriteRequest.state != "pending",
        WriteRequest.operation.in_(("endorse","revoke"))).order_by(WriteRequest.expires_at.desc()).limit(20))
    return {"items": items, "recent": [dict(request_id=_request_id(r), client_id=r.writer_id,
        operation=r.operation, state=r.state) for r in recent if
        (identity := db.get(Identity,r.writer_id)) and identity.provider_subject.startswith("mcp:")]}


@router.post("/approvals/{request_id}")
def decide_approval(
    request_id: str,
    body: DecisionBody,
    ctx: AccessContext = Depends(web_context),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    reserve_write(db)
    parts = request_id.split(":")
    if len(parts) not in (2,3):
        raise InvalidArgument("Invalid approval id")
    operation, key = parts[-2:]
    query = select(WriteRequest).where(
        WriteRequest.owner_id == str(ctx.owner_id), WriteRequest.operation == operation,
        WriteRequest.key == key)
    if len(parts) == 3:
        query = query.where(WriteRequest.writer_id == parts[0])
    matches = db.scalars(query.limit(2)).all()
    if len(matches) > 1:
        raise Conflict("Ambiguous request. Refresh approvals.")
    if not matches:
        raise NotFound("Approval not found")
    row = matches[0]
    credential = db.scalar(select(Credential).where(
        Credential.writer_id == row.writer_id, Credential.owner_id == row.owner_id,
        Credential.revoked_at.is_(None), Credential.expires_at > utcnow()))
    if credential is None or ensure_utc(row.expires_at) <= utcnow():
        raise Conflict("Approval or credential expired")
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
