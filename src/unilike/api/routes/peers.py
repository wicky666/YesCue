"""Authorized discovery peer corpus routes."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from unilike.api.deps import get_db, web_context
from unilike.discovery.peers import PeerService
from unilike.identity.context import AccessContext

router = APIRouter(tags=["discovery-peers"])


class PeerObjectIn(BaseModel):
    github_repo_id: str
    full_name: str | None = None
    html_url: str | None = None


class PeerUpsertIn(BaseModel):
    peer_key: str = Field(min_length=1, max_length=128)
    display_label: str = Field(min_length=1, max_length=256)
    consent_note: str = Field(min_length=1, max_length=2000)
    consent_confirmed: bool
    objects: list[PeerObjectIn] = Field(min_length=1, max_length=5000)
    expires_at: datetime | None = None


@router.get("/discovery/peers")
def list_peers(
    ctx: AccessContext = Depends(web_context),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return {"items": PeerService(db).list_peers(ctx)}


@router.post("/discovery/peers")
def upsert_peer(
    body: PeerUpsertIn,
    ctx: AccessContext = Depends(web_context),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    row = PeerService(db).upsert_peer(
        ctx,
        peer_key=body.peer_key,
        display_label=body.display_label,
        consent_note=body.consent_note,
        consent_confirmed=body.consent_confirmed,
        objects=[obj.model_dump() for obj in body.objects],
        expires_at=body.expires_at,
    )
    db.commit()
    return row


@router.delete("/discovery/peers/{peer_id}")
def revoke_peer(
    peer_id: str,
    ctx: AccessContext = Depends(web_context),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    PeerService(db).revoke_peer(ctx, peer_id)
    db.commit()
    return {"status": "revoked"}
