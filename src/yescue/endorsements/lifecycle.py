"""Endorsement create/update/restore/revoke, export, delete, and clear."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Iterable
from uuid import UUID, uuid4

from sqlalchemy import delete, select
from sqlalchemy.orm import Session, selectinload

from yescue.db.models import (
    Credential,
    DiscoveryFeedback,
    DiscoveryPeer,
    DiscoveryPeerObject,
    Dimension,
    Endorsement,
    EndorsementHistory,
    EndorsementValue,
    Identity,
    ImportRun,
    ObjectAlias,
    ObjectRow,
    RequestKeyTombstone,
    WriteRequest,
)
from yescue.domain_errors import Busy, Conflict, Forbidden, InvalidArgument, NotFound
from yescue.endorsements.queue import WriteRequestService, canonical_payload_hash
from yescue.identity.context import AccessContext
from yescue.identity.service import IdentityService
from yescue.objects.service import ObjectService
from yescue.timeutil import utcnow


@dataclass(frozen=True)
class ExportSnapshot:
    exported_at: datetime
    owner_id: str
    payload: dict[str, Any]

    def to_json(self) -> str:
        return json.dumps(self.payload, ensure_ascii=False, indent=2, default=str)


class EndorsementService:
    def __init__(self, session: Session) -> None:
        self.session = session
        self.identity = IdentityService(session)
        self.objects = ObjectService(session)
        self.writes = WriteRequestService(session)

    def get(self, ctx: AccessContext, endorsement_id: UUID) -> Endorsement:
        row = self._load(endorsement_id)
        self.identity.require_endorsement_access(ctx, row)
        return row

    def search(
        self,
        ctx: AccessContext,
        *,
        source_type: str | None = None,
        status: str | None = "active",
        object_id: UUID | None = None,
    ) -> list[Endorsement]:
        if not ctx.can_read():
            raise Forbidden("Read scope required")
        stmt = (
            select(Endorsement)
            .where(Endorsement.owner_id == str(ctx.owner_id))
            .options(selectinload(Endorsement.values))
            .order_by(Endorsement.updated_at.desc(), Endorsement.id.desc())
        )
        if source_type:
            stmt = stmt.where(Endorsement.source_type == source_type)
        if status:
            stmt = stmt.where(Endorsement.status == status)
        if object_id:
            stmt = stmt.where(Endorsement.object_id == str(object_id))
        return list(self.session.scalars(stmt).all())

    def upsert_human(
        self,
        ctx: AccessContext,
        *,
        object_id: UUID | None = None,
        url: str | None = None,
        dimensions: list[str] | None = None,
        reason: str | None = None,
        expected_version: int,
        idempotency_key: UUID,
    ) -> tuple[Endorsement, bool]:
        if ctx.kind != "web":
            raise Forbidden("human_direct writes require web credentials")
        dims = dimensions or ["general"]
        payload = {
            "object_id": str(object_id) if object_id else None,
            "url": url,
            "dimensions": dims,
            "reason": reason,
            "expected_version": expected_version,
            "source_type": "human_direct",
        }
        replay = self.writes.begin_or_replay(
            ctx,
            operation="endorse",
            key=str(idempotency_key),
            payload=payload,
            target_id=str(object_id) if object_id else None,
            expected_version=expected_version,
            require_approval=False,
        )
        if replay is not None and replay.result_id:
            row = self._load(UUID(replay.result_id))
            return row, True
        obj = self._resolve_object(object_id=object_id, url=url)
        row, replayed = self._upsert_row(
            owner_id=str(ctx.owner_id),
            actor_id=str(ctx.actor_id),
            writer_id=str(ctx.writer_id),
            object_id=obj.id,
            source_type="human_direct",
            dimensions=dims,
            reason=reason,
            expected_version=expected_version,
            allow_empty_dimensions=False,
        )
        self.writes.mark_consumed(
            owner_id=str(ctx.owner_id),
            writer_id=str(ctx.writer_id),
            operation="endorse",
            key=str(idempotency_key),
            result_id=row.id,
            result_version=row.version,
            payload_hash=canonical_payload_hash(payload),
        )
        return row, replayed

    def request_agent_endorse(
        self,
        ctx: AccessContext,
        *,
        object_id: UUID | None = None,
        url: str | None = None,
        dimensions: list[str] | None = None,
        reason: str | None = None,
        expected_version: int,
        idempotency_key: UUID,
    ) -> tuple[Endorsement, bool]:
        dims = dimensions or ["general"]
        payload = {
            "object_id": str(object_id) if object_id else None,
            "url": url,
            "dimensions": dims,
            "reason": reason,
            "expected_version": expected_version,
            "source_type": "user_directed_agent",
        }
        replay = self.writes.begin_or_replay(
            ctx,
            operation="endorse",
            key=str(idempotency_key),
            payload=payload,
            target_id=str(object_id) if object_id else None,
            expected_version=expected_version,
            require_approval=True,
        )
        if replay is not None and replay.result_id:
            return self._load(UUID(replay.result_id)), True

        # Approved path: begin_or_replay returned None after approval.
        obj = self._resolve_object(object_id=object_id, url=url)
        row, replayed = self._upsert_row(
            owner_id=str(ctx.owner_id),
            actor_id=str(ctx.owner_id),
            writer_id=str(ctx.writer_id),
            object_id=obj.id,
            source_type="user_directed_agent",
            dimensions=dims,
            reason=reason,
            expected_version=expected_version,
            allow_empty_dimensions=False,
        )
        self.writes.mark_consumed(
            owner_id=str(ctx.owner_id),
            writer_id=str(ctx.writer_id),
            operation="endorse",
            key=str(idempotency_key),
            result_id=row.id,
            result_version=row.version,
            payload_hash=canonical_payload_hash(payload),
        )
        return row, replayed

    def revoke(
        self,
        ctx: AccessContext,
        *,
        endorsement_id: UUID,
        expected_version: int,
        idempotency_key: UUID,
        require_approval: bool | None = None,
    ) -> tuple[Endorsement, bool]:
        row = self._load(endorsement_id)
        self.identity.require_endorsement_access(ctx, row, for_write=True)
        needs_approval = (
            require_approval
            if require_approval is not None
            else ctx.kind == "mcp"
        )
        payload = {
            "endorsement_id": str(endorsement_id),
            "expected_version": expected_version,
        }
        replay = self.writes.begin_or_replay(
            ctx,
            operation="revoke",
            key=str(idempotency_key),
            payload=payload,
            target_id=str(endorsement_id),
            expected_version=expected_version,
            require_approval=needs_approval,
        )
        if replay is not None and replay.result_id:
            return self._load(UUID(replay.result_id)), True

        if row.version != expected_version:
            raise Conflict("Stale endorsement version")
        if row.status == "revoked":
            self.writes.mark_consumed(
                owner_id=row.owner_id,
                writer_id=str(ctx.writer_id),
                operation="revoke",
                key=str(idempotency_key),
                result_id=row.id,
                result_version=row.version,
                payload_hash=canonical_payload_hash(payload),
            )
            return row, True

        now = utcnow()
        row.status = "revoked"
        row.version += 1
        row.updated_at = now
        self._add_history(row, action="revoke", writer_id=str(ctx.writer_id), fields=["status"])
        self.session.flush()
        self.writes.mark_consumed(
            owner_id=row.owner_id,
            writer_id=str(ctx.writer_id),
            operation="revoke",
            key=str(idempotency_key),
            result_id=row.id,
            result_version=row.version,
            payload_hash=canonical_payload_hash(payload),
        )
        return row, False

    def restore(
        self,
        ctx: AccessContext,
        *,
        endorsement_id: UUID,
        expected_version: int,
        dimensions: list[str] | None = None,
        reason: str | None = None,
    ) -> Endorsement:
        row = self._load(endorsement_id)
        self.identity.require_endorsement_access(ctx, row, for_write=True)
        if row.version != expected_version:
            raise Conflict("Stale endorsement version")
        if row.status != "revoked":
            raise Conflict("Only revoked endorsements can be restored")
        dims = dimensions if dimensions is not None else [v.dimension_key for v in row.values]
        if row.source_type == "native_star":
            dims = []
            reason = None
        elif not dims:
            raise InvalidArgument("Restore requires dimensions")
        now = utcnow()
        row.status = "active"
        row.reason = reason
        row.occurred_at = now
        row.version += 1
        row.updated_at = now
        self._replace_dimensions(row, dims)
        self._add_history(
            row,
            action="restore",
            writer_id=str(ctx.writer_id),
            fields=["status", "dimensions", "reason", "occurred_at"],
        )
        self.session.flush()
        return row

    def export_owner(self, ctx: AccessContext) -> ExportSnapshot:
        if not ctx.can_read():
            raise Forbidden("Read scope required")
        owner_id = str(ctx.owner_id)
        endorsements = list(
            self.session.scalars(
                select(Endorsement)
                .where(Endorsement.owner_id == owner_id)
                .options(selectinload(Endorsement.values), selectinload(Endorsement.history))
            ).all()
        )
        object_ids = {e.object_id for e in endorsements}
        objects = list(
            self.session.scalars(select(ObjectRow).where(ObjectRow.id.in_(object_ids))).all()
        ) if object_ids else []
        aliases = list(
            self.session.scalars(
                select(ObjectAlias).where(ObjectAlias.object_id.in_(object_ids))
            ).all()
        ) if object_ids else []
        runs = list(
            self.session.scalars(select(ImportRun).where(ImportRun.owner_id == owner_id)).all()
        )
        now = utcnow()
        payload = {
            "format": "yescue-export-v1",
            "exported_at": now.isoformat(),
            "owner_id": owner_id,
            "endorsements": [_endorsement_dict(e) for e in endorsements],
            "objects": [_object_dict(o) for o in objects],
            "aliases": [_alias_dict(a) for a in aliases],
            "feedback": [{"github_repo_id": f.github_repo_id, "kind": f.kind,
                          "updated_at": f.updated_at} for f in self.session.scalars(
                          select(DiscoveryFeedback).where(DiscoveryFeedback.owner_id == owner_id))],
            "import_runs": [_run_dict(r) for r in runs],
            "dimensions": [
                {"key": d.key, "label": d.label, "description": d.description}
                for d in self.session.scalars(select(Dimension)).all()
            ],
        }
        # Ensure no credentials leak.
        assert "credentials" not in payload
        assert "write_requests" not in payload
        return ExportSnapshot(exported_at=now, owner_id=owner_id, payload=payload)

    def delete_endorsement(self, ctx: AccessContext, endorsement_id: UUID) -> None:
        if self._has_active_import(str(ctx.owner_id)):
            raise Busy("Import in progress")
        row = self._load(endorsement_id)
        self.identity.require_endorsement_access(ctx, row, for_write=True)
        owner_id = row.owner_id
        object_id = row.object_id
        self.writes.tombstone_keys_for_endorsement(owner_id=owner_id, endorsement_id=row.id)
        self.session.delete(row)
        self.session.flush()
        remaining = self.session.scalar(
            select(Endorsement.id).where(Endorsement.object_id == object_id).limit(1)
        )
        if remaining is None:
            self.session.execute(delete(ObjectAlias).where(ObjectAlias.object_id == object_id))
            obj = self.session.get(ObjectRow, object_id)
            if obj is not None:
                self.session.delete(obj)
            self.session.flush()

    def clear_owner_database(
        self,
        ctx: AccessContext,
        *,
        database_path: Path,
        confirm: bool,
    ) -> None:
        if not confirm:
            raise InvalidArgument("Clear requires explicit confirmation")
        if self._has_active_import(str(ctx.owner_id)):
            raise Busy("Import in progress")
        owner_id = str(ctx.owner_id)
        engine = self.session.get_bind()
        # Order matters: endorsements reference import_runs via last_seen_run_id.
        peer_ids = select(DiscoveryPeer.id).where(DiscoveryPeer.owner_id == owner_id)
        self.session.execute(delete(DiscoveryPeerObject).where(DiscoveryPeerObject.peer_id.in_(peer_ids)))
        for model in (DiscoveryPeer, DiscoveryFeedback, WriteRequest, RequestKeyTombstone, Credential):
            self.session.execute(delete(model).where(model.owner_id == owner_id))  # type: ignore[arg-type]
        endorsements = list(
            self.session.scalars(select(Endorsement).where(Endorsement.owner_id == owner_id)).all()
        )
        object_ids = {e.object_id for e in endorsements}
        for row in endorsements:
            self.session.delete(row)
        self.session.flush()
        self.session.execute(delete(ImportRun).where(ImportRun.owner_id == owner_id))
        if object_ids:
            self.session.execute(delete(ObjectAlias).where(ObjectAlias.object_id.in_(object_ids)))
            self.session.execute(delete(ObjectRow).where(ObjectRow.id.in_(object_ids)))
        identities = list(
            self.session.scalars(select(Identity).where(Identity.owner_id == owner_id)).all()
        )
        for identity in identities:
            self.session.delete(identity)
        self.session.flush()
        self.session.commit()
        self.session.close()
        # Windows requires disposing pooled connections before unlink.
        if hasattr(engine, "dispose"):
            engine.dispose()
        import time

        for suffix in ("", "-wal", "-shm"):
            path = Path(str(database_path) + suffix) if suffix else database_path
            if not path.exists():
                continue
            last_error: OSError | None = None
            for _ in range(8):
                try:
                    path.unlink()
                    last_error = None
                    break
                except OSError as exc:  # WinError 32: file in use
                    last_error = exc
                    time.sleep(0.05)
            if last_error is not None and path.exists():
                # SQL rows already cleared; leftover file is recoverable on restart.
                raise Busy(
                    "Database cleared but file still locked by another local process; "
                    "stop MCP/API and delete the file manually if needed"
                ) from last_error


    def _has_active_import(self, owner_id: str) -> bool:
        active = self.session.scalar(
            select(ImportRun.id).where(
                ImportRun.owner_id == owner_id,
                ImportRun.status.in_(("queued", "running")),
            ).limit(1)
        )
        return active is not None

    def _resolve_object(self, *, object_id: UUID | None, url: str | None) -> ObjectRow:
        if (object_id is None) == (url is None):
            raise InvalidArgument("Provide exactly one of object_id or url")
        if object_id is not None:
            obj = self.session.get(ObjectRow, str(object_id))
            if obj is None:
                raise NotFound("Object not found")
            return obj
        assert url is not None
        return self.objects.register_web_url(url)

    def _load(self, endorsement_id: UUID) -> Endorsement:
        row = self.session.scalar(
            select(Endorsement)
            .where(Endorsement.id == str(endorsement_id))
            .options(selectinload(Endorsement.values), selectinload(Endorsement.history))
        )
        if row is None:
            raise NotFound("Endorsement not found")
        return row

    def _upsert_row(
        self,
        *,
        owner_id: str,
        actor_id: str,
        writer_id: str,
        object_id: str,
        source_type: str,
        dimensions: list[str],
        reason: str | None,
        expected_version: int,
        allow_empty_dimensions: bool,
    ) -> tuple[Endorsement, bool]:
        if source_type == "ai_independent":
            raise Forbidden("ai_independent is not allowed in Phase 1")
        if not allow_empty_dimensions and source_type != "native_star" and not dimensions:
            raise InvalidArgument("At least one dimension is required")
        if len(dimensions) != len(set(dimensions)):
            raise InvalidArgument("Dimensions must be unique")
        if source_type == "native_star" and reason is not None:
            raise InvalidArgument("native_star reason must be null")

        existing = self.session.scalar(
            select(Endorsement).where(
                Endorsement.owner_id == owner_id,
                Endorsement.object_id == object_id,
                Endorsement.source_type == source_type,
            ).options(selectinload(Endorsement.values))
        )
        now = utcnow()
        if existing is None:
            if expected_version != 0:
                raise Conflict("Expected version 0 for create")
            row = Endorsement(
                id=str(uuid4()),
                owner_id=owner_id,
                actor_id=actor_id,
                writer_id=writer_id,
                object_id=object_id,
                source_type=source_type,
                reason=reason,
                visibility="private",
                status="active",
                occurred_at=now,
                imported_at=now if source_type == "native_star" else None,
                created_at=now,
                updated_at=now,
                version=1,
            )
            self.session.add(row)
            self.session.flush()
            self._replace_dimensions(row, dimensions)
            self._add_history(row, action="create", writer_id=writer_id, fields=["*"])
            self.session.flush()
            return row, False

        if expected_version != existing.version:
            raise Conflict("Stale endorsement version")
        current_dims = sorted(v.dimension_key for v in existing.values)
        if (
            existing.status == "active"
            and current_dims == sorted(dimensions)
            and existing.reason == reason
        ):
            return existing, True

        action = "restore" if existing.status == "revoked" else "update"
        existing.reason = reason
        existing.status = "active"
        existing.writer_id = writer_id
        existing.version += 1
        existing.updated_at = now
        if action == "restore":
            existing.occurred_at = now
        self._replace_dimensions(existing, dimensions)
        fields = ["dimensions", "reason", "status"]
        if action == "restore":
            fields.append("occurred_at")
        self._add_history(existing, action=action, writer_id=writer_id, fields=fields)
        self.session.flush()
        return existing, False

    def _replace_dimensions(self, row: Endorsement, dimensions: Iterable[str]) -> None:
        row.values.clear()
        self.session.flush()
        for key in dimensions:
            row.values.append(EndorsementValue(endorsement_id=row.id, dimension_key=key))
        self.session.flush()

    def _add_history(
        self,
        row: Endorsement,
        *,
        action: str,
        writer_id: str,
        fields: list[str],
    ) -> None:
        self.session.add(
            EndorsementHistory(
                id=str(uuid4()),
                endorsement_id=row.id,
                version=row.version,
                action=action,
                writer_id=writer_id,
                occurred_at=utcnow(),
                changed_fields=fields,
            )
        )


def _endorsement_dict(row: Endorsement) -> dict[str, Any]:
    return {
        "id": row.id,
        "object_id": row.object_id,
        "source_type": row.source_type,
        "dimensions": sorted(v.dimension_key for v in row.values),
        "reason": row.reason,
        "visibility": row.visibility,
        "status": row.status,
        "version": row.version,
        "occurred_at": row.occurred_at,
        "imported_at": row.imported_at,
        "updated_at": row.updated_at,
        "history": [
            {
                "version": h.version,
                "action": h.action,
                "occurred_at": h.occurred_at,
                "changed_fields": h.changed_fields,
            }
            for h in sorted(row.history, key=lambda x: x.version)
        ],
    }


def _object_dict(row: ObjectRow) -> dict[str, Any]:
    return {
        "id": row.id,
        "canonical_key": row.canonical_key,
        "type": row.type,
        "source": row.source,
        "external_id": row.external_id,
        "url": row.url,
        "title": row.title,
        "metadata": {k:v for k,v in (row.object_metadata or {}).items() if k in {
            "language","full_name","topics","description","stargazers_count","normalized_url"}},
        "observed_at": row.observed_at,
    }


def _alias_dict(row: ObjectAlias) -> dict[str, Any]:
    return {
        "id": row.id,
        "object_id": row.object_id,
        "alias_key": row.alias_key,
        "source": row.source,
        "valid_from": row.valid_from,
        "valid_until": row.valid_until,
    }


def _run_dict(row: ImportRun) -> dict[str, Any]:
    return {
        "id": row.id,
        "provider": row.provider,
        "scope": row.scope,
        "status": row.status,
        "page": row.page,
        "counts": row.counts,
        "started_at": row.started_at,
        "finished_at": row.finished_at,
    }
