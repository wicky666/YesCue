"""MCP tool runtime: auth, DB sessions, and domain calls."""

from __future__ import annotations

import json
import os
from datetime import datetime
from pathlib import Path
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy.orm import Session, sessionmaker

from yescue.api.serializers import endorse_result_json, endorsement_json
from yescue.api.state import REVISION_KEY
from yescue.db.engine import create_session_factory, make_engine
from yescue.db.migrate import upgrade_head
from yescue.db.models import AppMeta, ObjectRow
from yescue.db.seeds import seed_dimensions
from yescue.domain_errors import ApprovalRequired, DomainError
from yescue.endorsements import EndorsementService
from yescue.endorsements.query import search_endorsements
from yescue.errors import ErrorCode
from yescue.identity import IdentityService, Scope, bootstrap_owner
from yescue.identity.context import AccessContext
from yescue.identity.service import get_hmac_key
from yescue.paths import ensure_data_dir, resolve_database_path
from yescue.profile import ProfileService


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
        token = os.environ.get("YESCUE_MCP_TOKEN", "").strip()
        if not token:
            from yescue.domain_errors import Unauthenticated

            raise Unauthenticated("YESCUE_MCP_TOKEN is not configured")
        session = self.session_scope()
        try:
            ctx = IdentityService(session).authenticate(token)
            if not ctx.can_read():
                from yescue.domain_errors import Forbidden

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
            from yescue.domain_errors import NotFound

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
    from yescue.discovery.dispatch import discover
    from yescue.github.client import GitHubClient

    allowed = {
        key: kwargs[key]
        for key in (
            "mode",
            "limit",
            "created_within_days",
            "max_stars",
            "min_score",
            "prefer_indie",
            "commercial_research",
            "min_similarity",
            "client_factory",
        )
        if key in kwargs
    }
    ctx = runtime.authenticate()
    session = runtime.session_scope()
    try:
        factory = allowed.pop("client_factory", None) or GitHubClient
        return discover(session, ctx, client_factory=factory, **allowed)
    finally:
        session.close()


def tool_endorse(runtime: McpRuntime, **kwargs: Any) -> dict[str, Any]:
    ctx = runtime.authenticate()
    if Scope.REQUEST_WRITE.value not in ctx.scopes:
        from yescue.domain_errors import Forbidden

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
        from yescue.domain_errors import Forbidden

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
    override = os.environ.get("YESCUE_DATABASE_PATH", "").strip()
    return resolve_database_path(override=Path(override) if override else None)
