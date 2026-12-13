"""Confirmation queue, idempotent replay, expiry, and key digests."""

from __future__ import annotations

import hashlib
import hmac
import json
from datetime import timedelta
from typing import Any
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from yescue.db.engine import reserve_write
from yescue.db.models import RequestKeyTombstone, WriteRequest
from yescue.domain_errors import ApprovalRequired, Conflict, Forbidden, InvalidArgument
from yescue.identity.context import AccessContext, Scope
from yescue.identity.service import get_hmac_key
from yescue.timeutil import ensure_utc, utcnow

PENDING_TTL = timedelta(minutes=5)
MAX_PENDING_PER_WRITER = 5


def canonical_payload_hash(payload: dict[str, Any]) -> str:
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def request_key_hmac(secret: str, *, owner_id: str, writer_id: str, operation: str, key: str) -> str:
    message = f"{owner_id}|{writer_id}|{operation}|{key}".encode("utf-8")
    return hmac.new(secret.encode("utf-8"), message, hashlib.sha256).hexdigest()


class WriteRequestService:
    def __init__(self, session: Session) -> None:
        self.session = session

    def begin_or_replay(
        self,
        ctx: AccessContext,
        *,
        operation: str,
        key: str,
        payload: dict[str, Any],
        target_id: str | None,
        expected_version: int | None,
        require_approval: bool,
    ) -> WriteRequest | None:
        """
        Return a consumed request for idempotent replay, raise ApprovalRequired
        for new pending rows, or return None when the caller may write immediately
        (web path without approval).
        """
        ctx.require_scope(Scope.READ)
        reserve_write(self.session)
        owner_id = str(ctx.owner_id)
        writer_id = str(ctx.writer_id)
        payload_hash = canonical_payload_hash(payload)
        secret = get_hmac_key(self.session)
        tomb = request_key_hmac(
            secret, owner_id=owner_id, writer_id=writer_id, operation=operation, key=key
        )
        if self.session.get(RequestKeyTombstone, tomb) is not None:
            raise Conflict("Idempotency key was retired after deletion")

        existing = self.session.get(
            WriteRequest,
            (owner_id, writer_id, operation, key),
            populate_existing=True,
        )
        now = utcnow()
        if existing is not None:
            if existing.state == "consumed" and existing.payload_hash == payload_hash:
                return existing
            if existing.state == "consumed" and existing.payload_hash != payload_hash:
                raise Conflict("Idempotency key reused with different payload")
            if existing.state == "pending":
                if ensure_utc(existing.expires_at) <= now:
                    existing.state = "expired"
                    existing.pending_payload = None
                    self.session.flush()
                elif existing.payload_hash != payload_hash:
                    raise Conflict("Pending request parameters changed")
                else:
                    raise ApprovalRequired(
                        "Write still awaiting Web approval",
                        request_id=f"{writer_id}:{operation}:{key}",
                    )
            if existing.state == "approved" and ensure_utc(existing.expires_at) <= now:
                raise Conflict("Approval expired. Submit a new request.")
            if existing.state == "approved" and existing.payload_hash == payload_hash:
                return None
            if existing.state in {"rejected", "expired"}:
                raise Conflict("Request ended. Submit a new request.")
            elif existing.state == "approved" and existing.payload_hash != payload_hash:
                raise Conflict("Approved request parameters changed")

        if not require_approval:
            return None

        ctx.require_scope(Scope.REQUEST_WRITE)
        pending_count = self.session.scalar(
            select(func.count())
            .select_from(WriteRequest)
            .where(
                WriteRequest.owner_id == owner_id,
                WriteRequest.writer_id == writer_id,
                WriteRequest.state == "pending",
            )
        )
        if (pending_count or 0) >= MAX_PENDING_PER_WRITER:
            raise Forbidden("Too many pending write requests")

        row = WriteRequest(
            owner_id=owner_id,
            writer_id=writer_id,
            operation=operation,
            key=key,
            payload_hash=payload_hash,
            target_id=target_id,
            expected_version=expected_version,
            pending_payload=payload,
            state="pending",
            expires_at=now + PENDING_TTL,
            result_id=None,
            result_version=None,
        )
        self.session.add(row)
        self.session.flush()
        raise ApprovalRequired(
            "Web approval required before write",
            request_id=f"{writer_id}:{operation}:{key}",
        )

    def approve(self, *, owner_id: str, writer_id: str, operation: str, key: str) -> WriteRequest:
        row = self.session.get(WriteRequest, (owner_id, writer_id, operation, key))
        if row is None:
            raise InvalidArgument("Unknown write request")
        if row.state != "pending":
            raise Conflict(f"Request is {row.state}")
        if ensure_utc(row.expires_at) <= utcnow():
            row.state = "expired"
            row.pending_payload = None
            self.session.flush()
            raise Conflict("Request expired")
        row.state = "approved"
        self.session.flush()
        return row

    def reject(self, *, owner_id: str, writer_id: str, operation: str, key: str) -> WriteRequest:
        row = self.session.get(WriteRequest, (owner_id, writer_id, operation, key))
        if row is None:
            raise InvalidArgument("Unknown write request")
        row.state = "rejected"
        row.pending_payload = None
        self.session.flush()
        return row

    def mark_consumed(
        self,
        *,
        owner_id: str,
        writer_id: str,
        operation: str,
        key: str,
        result_id: str,
        result_version: int,
        payload_hash: str,
    ) -> WriteRequest:
        row = self.session.get(WriteRequest, (owner_id, writer_id, operation, key))
        if row is None:
            row = WriteRequest(
                owner_id=owner_id,
                writer_id=writer_id,
                operation=operation,
                key=key,
                payload_hash=payload_hash,
                target_id=result_id,
                expected_version=None,
                pending_payload=None,
                state="consumed",
                expires_at=utcnow(),
                result_id=result_id,
                result_version=result_version,
            )
            self.session.add(row)
        else:
            row.state = "consumed"
            row.pending_payload = None
            row.result_id = result_id
            row.result_version = result_version
            row.payload_hash = payload_hash
        self.session.flush()
        return row

    def expire_pending(self) -> int:
        now = utcnow()
        rows = self.session.scalars(
            select(WriteRequest).where(WriteRequest.state.in_(("pending", "approved")))
        ).all()
        expired = 0
        for row in rows:
            if ensure_utc(row.expires_at) <= now:
                row.state = "expired"
                row.pending_payload = None
                expired += 1
        self.session.flush()
        return expired

    def tombstone_keys_for_endorsement(self, *, owner_id: str, endorsement_id: str) -> int:
        secret = get_hmac_key(self.session)
        rows = self.session.scalars(
            select(WriteRequest).where(
                WriteRequest.owner_id == owner_id,
                WriteRequest.result_id == endorsement_id,
            )
        ).all()
        count = 0
        for row in rows:
            digest = request_key_hmac(
                secret,
                owner_id=row.owner_id,
                writer_id=row.writer_id,
                operation=row.operation,
                key=row.key,
            )
            if self.session.get(RequestKeyTombstone, digest) is None:
                self.session.add(
                    RequestKeyTombstone(hmac=digest, owner_id=owner_id, created_at=utcnow())
                )
                count += 1
            self.session.delete(row)
        self.session.flush()
        return count
