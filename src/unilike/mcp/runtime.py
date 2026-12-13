"""MCP tool runtime: auth, DB sessions, and domain calls."""

from __future__ import annotations

import json
import os
from datetime import datetime
from pathlib import Path
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy.orm import Session, sessionmaker

from unilike.api.serializers import endorse_result_json, endorsement_json
from unilike.api.state import REVISION_KEY
from unilike.db.engine import create_session_factory, make_engine
from unilike.db.migrate import upgrade_head
from unilike.db.models import AppMeta, ObjectRow
from unilike.db.seeds import seed_dimensions
from unilike.domain_errors import ApprovalRequired, DomainError
from unilike.endorsements import EndorsementService
from unilike.endorsements.query import search_endorsements
from unilike.errors import ErrorCode
from unilike.identity import IdentityService, Scope, bootstrap_owner
from unilike.identity.context import AccessContext
from unilike.identity.service import get_hmac_key
from unilike.paths import ensure_data_dir, resolve_database_path
from unilike.profile import ProfileService


class McpRuntime:
    def __init__(self, database_path: Path) -> None:
        ensure_data_dir(database_path.parent)
        upgrade_head(database_path=database_path)
        self.database_path = database_path
        self.engine = make_engine(database_path)
        self.session_factory: sessionmaker[Session] = create_session_factory(self.engine)
        with self.session_scope() as session:
            bootstrap_owner(session)
            seed_dimensions(session)
            self.secret = get_hmac_key(session)

    def session_scope(self) -> Session:
        return self.session_factory()

    def authenticate(self) -> AccessContext:
        token = os.environ.get("UNILIKE_MCP_TOKEN", "").strip()
        if not token:
            from unilike.domain_errors import Unauthenticated

            raise Unauthenticated("UNILIKE_MCP_TOKEN is not configured")
        session = self.session_scope()
        try:
            ctx = IdentityService(session).authenticate(token)
            if not ctx.can_read():
                from unilike.domain_errors import Forbidden

                raise Forbidden("Read scope required")
            # Detach-friendly copy: commit not needed
            session.commit()
            return ctx
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    def get_revision(self, session: Session) -> int:
        row = session.get(AppMeta, REVISION_KEY)
        return int(row.value) if row else 0

    def bump_revision(self, session: Session) -> None:
        row = session.get(AppMeta, REVISION_KEY)
        if row is None:
            session.add(AppMeta(key=REVISION_KEY, value="1"))
        else:
            row.value = str(int(row.value) + 1)
        session.flush()


def error_payload(exc: DomainError, *, request_id: str | None = None) -> dict[str, Any]:
    body: dict[str, Any] = {
        "error": {
            "code": exc.code.value,
            "message": str(exc),
            "request_id": request_id or str(uuid4()),
            "retryable": exc.retryable,
        }
    }
    if isinstance(exc, ApprovalRequired):
        body["error"]["approval_request_id"] = exc.request_id
    return body


def parse_optional_dt(value: str | None) -> datetime | None:
    if value is None or value == "":
        return None
    text = value.replace("Z", "+00:00")
    return datetime.fromisoformat(text)


def tool_get(runtime: McpRuntime, endorsement_id: str) -> dict[str, Any]:
    ctx = runtime.authenticate()
    session = runtime.session_scope()
    try:
        row = EndorsementService(session).get(ctx, UUID(endorsement_id))
        obj = session.get(ObjectRow, row.object_id)
        if obj is None:
            from unilike.domain_errors import NotFound

            raise NotFound("Object missing")
        return endorsement_json(row, obj)
    finally:
        session.close()


def tool_search(runtime: McpRuntime, **kwargs: Any) -> dict[str, Any]:
    ctx = runtime.authenticate()
    session = runtime.session_scope()
    try:
        object_id = kwargs.get("object_id")
        return search_endorsements(
            session,
            ctx,
            secret=runtime.secret,
            data_revision=runtime.get_revision(session),
            source_type=kwargs.get("source_type"),
            object_id=UUID(object_id) if object_id else None,
            dimension=kwargs.get("dimension"),
            q=kwargs.get("q"),
            status=kwargs.get("status") or "active",
            limit=int(kwargs.get("limit") or 20),
            cursor=kwargs.get("cursor"),
            from_time=parse_optional_dt(kwargs.get("from_") or kwargs.get("from")),
            to_time=parse_optional_dt(kwargs.get("to")),
        )
    finally:
        session.close()


def tool_profile(runtime: McpRuntime, **kwargs: Any) -> dict[str, Any]:
    ctx = runtime.authenticate()
    session = runtime.session_scope()
    try:
        return ProfileService(session).get_profile(
            ctx,
            source_type=kwargs.get("source_type"),
            from_time=parse_optional_dt(kwargs.get("from_") or kwargs.get("from")),
            to_time=parse_optional_dt(kwargs.get("to")),
        )
    finally:
        session.close()


def tool_discover(runtime: McpRuntime, **kwargs: Any) -> dict[str, Any]:
    """Discovery for agent queries: collaborative (peers) or personal match."""
    from unilike.discovery import DiscoverQuery, DiscoverService
    from unilike.discovery.collaborative_service import CollaborativeDiscoverService
    from unilike.discovery.peers import PeerService

    ctx = runtime.authenticate()
    session = runtime.session_scope()
    try:
        mode = str(kwargs.get("mode") or "auto")
        limit = int(kwargs.get("limit") or 10)
        if mode == "auto":
            mode = "collaborative" if PeerService(session).load_peer_sets(ctx) else "personal"
        if mode == "collaborative":
            payload = CollaborativeDiscoverService(session).discover(
                ctx,
                limit=limit,
                min_similarity=float(
                    kwargs.get("min_similarity")
                    if kwargs.get("min_similarity") is not None
                    else 0.05
                ),
            )
            payload["mode"] = "collaborative"
            return payload

        created = kwargs.get("created_within_days", 30)
        max_stars = kwargs.get("max_stars", 500)
        query = DiscoverQuery(
            limit=limit,
            created_within_days=int(created) if created is not None else None,
            max_stars=int(max_stars) if max_stars is not None else None,
            min_score=float(kwargs.get("min_score") if kwargs.get("min_score") is not None else 0.05),
            prefer_indie=bool(
                True if kwargs.get("prefer_indie") is None else kwargs.get("prefer_indie")
            ),
            commercial_research=bool(
                True
                if kwargs.get("commercial_research") is None
                else kwargs.get("commercial_research")
            ),
        )
        service = DiscoverService(session)
        payload = service.to_dict(service.discover(ctx, query))
        payload["mode"] = "personal"
        return payload
    finally:
        session.close()


def tool_endorse(runtime: McpRuntime, **kwargs: Any) -> dict[str, Any]:
    ctx = runtime.authenticate()
    if Scope.REQUEST_WRITE.value not in ctx.scopes:
        from unilike.domain_errors import Forbidden

        raise Forbidden("request_write scope required")
    session = runtime.session_scope()
    try:
        svc = EndorsementService(session)
        object_id = kwargs.get("object_id")
        row, replayed = svc.request_agent_endorse(
            ctx,
            object_id=UUID(object_id) if object_id else None,
            url=kwargs.get("url"),
            dimensions=kwargs.get("dimensions"),
            reason=kwargs.get("reason"),
            expected_version=int(kwargs["expected_version"]),
            idempotency_key=UUID(kwargs["idempotency_key"]),
        )
        if not replayed:
            runtime.bump_revision(session)
        session.commit()
        return endorse_result_json(row, replayed=replayed)
    except ApprovalRequired:
        # Persist the pending queue row before surfacing APPROVAL_REQUIRED.
        session.commit()
        raise
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def tool_revoke(runtime: McpRuntime, **kwargs: Any) -> dict[str, Any]:
    ctx = runtime.authenticate()
    if Scope.REQUEST_WRITE.value not in ctx.scopes:
        from unilike.domain_errors import Forbidden

        raise Forbidden("request_write scope required")
    session = runtime.session_scope()
    try:
        svc = EndorsementService(session)
        row, replayed = svc.revoke(
            ctx,
            endorsement_id=UUID(kwargs["endorsement_id"]),
            expected_version=int(kwargs["expected_version"]),
            idempotency_key=UUID(kwargs["idempotency_key"]),
            require_approval=True,
        )
        if not replayed:
            runtime.bump_revision(session)
        session.commit()
        return endorse_result_json(row, replayed=replayed)
    except ApprovalRequired:
        session.commit()
        raise
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def database_path_from_env() -> Path:
    override = os.environ.get("UNILIKE_DATABASE_PATH", "").strip()
    return resolve_database_path(override=Path(override) if override else None)
