"""Identity bootstrap, credentials, and resource access policy."""

from __future__ import annotations

import hashlib
import secrets
from datetime import timedelta
from uuid import UUID, uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from unilike.db.models import AppMeta, Credential, Endorsement, Identity
from unilike.domain_errors import Forbidden, NotFound, Unauthenticated
from unilike.identity.context import AccessContext, Scope
from unilike.timeutil import ensure_utc, utcnow

HMAC_KEY_NAME = "request_hmac_key"


def bootstrap_owner(session: Session) -> Identity:
    """Create the local owner identity and HMAC secret if missing."""
    existing = session.scalar(select(Identity).where(Identity.type == "local").limit(1))
    if existing is not None:
        _ensure_hmac_key(session)
        return existing
    owner_id = str(uuid4())
    now = utcnow()
    owner = Identity(
        id=owner_id,
        owner_id=owner_id,
        type="local",
        provider="local",
        provider_subject=owner_id,
        created_at=now,
    )
    session.add(owner)
    importer = Identity(
        id=str(uuid4()),
        owner_id=owner_id,
        type="agent",
        provider="internal",
        provider_subject="github-import",
        created_at=now,
    )
    session.add(importer)
    _ensure_hmac_key(session)
    session.flush()
    return owner


def _ensure_hmac_key(session: Session) -> str:
    row = session.get(AppMeta, HMAC_KEY_NAME)
    if row is not None:
        return row.value
    value = secrets.token_hex(32)
    session.add(AppMeta(key=HMAC_KEY_NAME, value=value))
    session.flush()
    return value


def get_hmac_key(session: Session) -> str:
    return _ensure_hmac_key(session)


class IdentityService:
    def __init__(self, session: Session) -> None:
        self.session = session

    def get_local_owner(self) -> Identity:
        owner = self.session.scalar(select(Identity).where(Identity.type == "local").limit(1))
        if owner is None:
            raise NotFound("Local owner not initialized")
        return owner

    def create_agent_identity(self, *, owner_id: str, subject: str) -> Identity:
        identity = Identity(
            id=str(uuid4()),
            owner_id=owner_id,
            type="agent",
            provider="mcp",
            provider_subject=subject,
            created_at=utcnow(),
        )
        self.session.add(identity)
        self.session.flush()
        return identity

    def issue_credential(
        self,
        *,
        owner_id: str,
        writer_id: str,
        kind: str,
        scopes: list[str],
        ttl: timedelta,
        secret: str | None = None,
    ) -> tuple[Credential, str]:
        raw = secret or secrets.token_urlsafe(32)
        digest = hashlib.sha256(raw.encode("utf-8")).hexdigest()
        cred = Credential(
            id=str(uuid4()),
            owner_id=owner_id,
            writer_id=writer_id,
            kind=kind,
            secret_hash=digest,
            scopes=list(scopes),
            expires_at=utcnow() + ttl,
            revoked_at=None,
        )
        self.session.add(cred)
        self.session.flush()
        return cred, raw

    def authenticate(self, raw_secret: str) -> AccessContext:
        digest = hashlib.sha256(raw_secret.encode("utf-8")).hexdigest()
        cred = self.session.scalar(
            select(Credential).where(Credential.secret_hash == digest)
        )
        if cred is None:
            raise Unauthenticated("Unknown credential")
        if cred.revoked_at is not None:
            raise Unauthenticated("Credential revoked")
        if ensure_utc(cred.expires_at) <= utcnow():
            raise Unauthenticated("Credential expired")

        return AccessContext(
            owner_id=UUID(cred.owner_id),
            actor_id=UUID(cred.writer_id),
            writer_id=UUID(cred.writer_id),
            scopes=frozenset(str(s) for s in cred.scopes),
            credential_id=UUID(cred.id),
            kind=cred.kind,
        )

    def revoke_credential(self, credential_id: str, *, owner_id: str) -> None:
        cred = self.session.get(Credential, credential_id)
        if cred is None or cred.owner_id != owner_id:
            raise NotFound("Credential not found")
        cred.revoked_at = utcnow()
        self.session.flush()

    def require_endorsement_access(
        self,
        ctx: AccessContext,
        endorsement: Endorsement,
        *,
        for_write: bool = False,
    ) -> None:
        if not ctx.can_read():
            raise Forbidden("Read scope required")
        ctx.require_owner(UUID(endorsement.owner_id))
        if not for_write:
            return
        if ctx.kind == "web":
            # Web owner may manage human_direct and agent records for self.
            return
        if endorsement.source_type == "user_directed_agent":
            if endorsement.writer_id != str(ctx.writer_id):
                raise Forbidden("Agent may only modify own delegated records")
            ctx.require_scope(Scope.REQUEST_WRITE)
            return
        raise Forbidden("Writer cannot modify this source type")

    def assert_same_owner_identity(self, owner_id: str, identity_id: str) -> Identity:
        identity = self.session.get(Identity, identity_id)
        if identity is None or identity.owner_id != owner_id:
            raise Forbidden("Cross-owner identity reference denied")
        return identity
