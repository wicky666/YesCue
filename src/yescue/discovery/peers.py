"""Owner-scoped authorized peer corpora for collaborative discovery."""

from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from yescue.db.models import DiscoveryPeer, DiscoveryPeerObject
from yescue.domain_errors import Forbidden, InvalidArgument, NotFound
from yescue.graph.collaborative import PeerSet
from yescue.identity.context import AccessContext
from yescue.timeutil import ensure_utc, utcnow


class PeerService:
    def __init__(self, session: Session) -> None:
        self.session = session

    def list_peers(self, ctx: AccessContext) -> list[dict[str, Any]]:
        rows = self._active_peers(ctx)
        return [self._peer_json(row) for row in rows]

    def upsert_peer(
        self,
        ctx: AccessContext,
        *,
        peer_key: str,
        display_label: str,
        consent_note: str,
        consent_confirmed: bool,
        objects: list[dict[str, Any]],
        expires_at: datetime | None = None,
    ) -> dict[str, Any]:
        if ctx.kind != "web":
            raise Forbidden("Peer corpus writes require web credentials")
        # Only ephemeral, explicitly reviewed fixture sessions can exercise CF.
        # No HTTP/MCP input, environment flag or persisted note grants permission.
        if peer_key not in self.session.info.get("fixture_peer_keys", ()):
            raise Forbidden("Peer intake is closed pending independent consent review")
        if not consent_confirmed:
            raise InvalidArgument("consent_confirmed must be true")
        key = peer_key.strip()
        label = display_label.strip()
        note = consent_note.strip()
        if not key or not label or not note:
            raise InvalidArgument("peer_key, display_label, and consent_note are required")
        if len(objects) == 0:
            raise InvalidArgument("objects must not be empty")
        if len(objects) > 5000:
            raise InvalidArgument("objects exceeds limit 5000")

        now = utcnow()
        existing = self.session.scalar(
            select(DiscoveryPeer).where(
                DiscoveryPeer.owner_id == str(ctx.owner_id),
                DiscoveryPeer.peer_key == key,
            )
        )
        if existing is None:
            peer = DiscoveryPeer(
                id=str(uuid4()),
                owner_id=str(ctx.owner_id),
                peer_key=key,
                display_label=label,
                consent_note=note,
                created_at=now,
                expires_at=expires_at,
                revoked_at=None,
            )
            self.session.add(peer)
            self.session.flush()
        else:
            peer = existing
            peer.display_label = label
            peer.consent_note = note
            peer.expires_at = expires_at
            peer.revoked_at = None
            for old in list(peer.objects):
                self.session.delete(old)
            self.session.flush()

        seen: set[str] = set()
        for raw in objects:
            repo_id = str(raw.get("github_repo_id") or "").strip()
            if not repo_id or repo_id in seen:
                continue
            seen.add(repo_id)
            full_name = raw.get("full_name")
            html_url = raw.get("html_url")
            self.session.add(
                DiscoveryPeerObject(
                    id=str(uuid4()),
                    peer_id=peer.id,
                    github_repo_id=repo_id,
                    full_name=str(full_name) if full_name else None,
                    html_url=str(html_url) if html_url else None,
                    created_at=now,
                )
            )
        self.session.flush()
        self.session.refresh(peer)
        return self._peer_json(peer)

    def revoke_peer(self, ctx: AccessContext, peer_id: str) -> None:
        if ctx.kind != "web":
            raise Forbidden("Peer corpus writes require web credentials")
        peer = self.session.get(DiscoveryPeer, peer_id)
        if peer is None or peer.owner_id != str(ctx.owner_id):
            raise NotFound("Peer not found")
        peer.revoked_at = utcnow()
        self.session.flush()

    def load_peer_sets(self, ctx: AccessContext) -> list[PeerSet]:
        rows = self._active_peers(ctx)
        out: list[PeerSet] = []
        for peer in rows:
            ids: set[str] = set()
            meta: dict[str, dict[str, str | None]] = {}
            for obj in peer.objects:
                ids.add(obj.github_repo_id)
                meta[obj.github_repo_id] = {
                    "full_name": obj.full_name,
                    "html_url": obj.html_url,
                }
            if ids:
                out.append(
                    PeerSet(
                        peer_id=peer.id,
                        peer_key=peer.peer_key,
                        label=peer.display_label,
                        object_ids=frozenset(ids),
                        meta_by_id=meta,
                    )
                )
        return out

    def _active_peers(self, ctx: AccessContext) -> list[DiscoveryPeer]:
        reviewed = self.session.info.get("fixture_peer_keys")
        if not reviewed:
            return []
        now = utcnow()
        rows = list(
            self.session.scalars(
                select(DiscoveryPeer)
                .where(
                    DiscoveryPeer.owner_id == str(ctx.owner_id),
                    DiscoveryPeer.revoked_at.is_(None),
                    DiscoveryPeer.peer_key.in_(reviewed),
                )
                .options(selectinload(DiscoveryPeer.objects))
            ).all()
        )
        active: list[DiscoveryPeer] = []
        for peer in rows:
            if peer.expires_at is not None and ensure_utc(peer.expires_at) <= now:
                continue
            active.append(peer)
        return active

    @staticmethod
    def _peer_json(peer: DiscoveryPeer) -> dict[str, Any]:
        return {
            "peer_id": peer.id,
            "peer_key": peer.peer_key,
            "display_label": peer.display_label,
            "consent_note": peer.consent_note,
            "object_count": len(peer.objects),
            "created_at": peer.created_at.isoformat(),
            "expires_at": peer.expires_at.isoformat() if peer.expires_at else None,
            "revoked_at": peer.revoked_at.isoformat() if peer.revoked_at else None,
        }
