"""MCP client credential management."""

from __future__ import annotations

from datetime import timedelta
from typing import Any
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, Response
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from yescue.api.deps import get_db, web_context
from yescue.db.engine import reserve_write
from yescue.db.models import Credential, Identity, WriteRequest
from yescue.domain_errors import Forbidden, NotFound
from yescue.identity import IdentityService, Scope
from yescue.identity.context import AccessContext
from yescue.timeutil import utcnow

router = APIRouter(tags=["clients"])
MAX_CLIENTS = 10


class CreateClientBody(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=64)
    request_write: bool = False
    confirmed: bool = False


@router.post("/clients", status_code=201)
def create_client(
    body: CreateClientBody,
    ctx: AccessContext = Depends(web_context),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    if not body.confirmed:
        raise Forbidden("Client creation requires confirmation")
    reserve_write(db)
    identity = IdentityService(db)
    active = list(
        db.scalars(
            select(Credential).where(
                Credential.owner_id == str(ctx.owner_id),
                Credential.kind == "mcp",
                Credential.revoked_at.is_(None),
                Credential.expires_at > utcnow(),
            )
        )
    )
    if len(active) >= MAX_CLIENTS:
        raise Forbidden("Too many active clients")
    agent = identity.create_agent_identity(
        owner_id=str(ctx.owner_id), subject=f"mcp:{body.name}:{uuid4()}"
    )
    scopes = [Scope.READ.value]
    if body.request_write:
        scopes.append(Scope.REQUEST_WRITE.value)
    cred, secret = identity.issue_credential(
        owner_id=str(ctx.owner_id),
        writer_id=agent.id,
        kind="mcp",
        scopes=scopes,
        ttl=timedelta(days=30),
    )
    # stash display name in scopes metadata via unused approach: return name only once
    return {
        "id": cred.id,
        "name": body.name,
        "secret": secret,
        "expires_at": cred.expires_at.isoformat().replace("+00:00", "Z"),
        "scopes": scopes,
    }


@router.get("/clients")
def list_clients(
    ctx: AccessContext = Depends(web_context),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    rows = list(
        db.scalars(
            select(Credential).where(
                Credential.owner_id == str(ctx.owner_id),
                Credential.kind == "mcp",
                Credential.revoked_at.is_(None),
                Credential.expires_at > utcnow(),
            )
        )
    )
    return {
        "items": [
            {
                "id": row.id,
                "name": db.get(Identity, row.writer_id).provider_subject.removeprefix("mcp:").rsplit(":", 1)[0],
                "scopes": row.scopes,
                "expires_at": row.expires_at.isoformat().replace("+00:00", "Z"),
            }
            for row in rows
        ]
    }


@router.delete("/clients/{client_id}", status_code=204)
def revoke_client(
    client_id: UUID,
    ctx: AccessContext = Depends(web_context),
    db: Session = Depends(get_db),
) -> Response:
    reserve_write(db)
    identity = IdentityService(db)
    identity.revoke_credential(str(client_id), owner_id=str(ctx.owner_id))
    # Drop pending write requests for this writer.
    cred = db.get(Credential, str(client_id))
    if cred is None:
        raise NotFound("Client not found")
    pending = list(
        db.scalars(
            select(WriteRequest).where(
                WriteRequest.owner_id == str(ctx.owner_id),
                WriteRequest.writer_id == cred.writer_id,
                WriteRequest.state.in_(("pending","approved")),
            )
        )
    )
    for row in pending:
        row.state = "rejected"
        row.pending_payload = None
    db.flush()
    return Response(status_code=204, headers={"Cache-Control": "no-store"})
