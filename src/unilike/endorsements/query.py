"""Shared endorsement search used by REST and MCP."""

from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from unilike.api.cursors import decode_cursor, filter_fingerprint, sign_cursor
from unilike.api.serializers import endorsement_json
from unilike.db.models import Endorsement, ObjectRow
from unilike.identity.context import AccessContext
from unilike.timeutil import utcnow


def search_endorsements(
    session: Session,
    ctx: AccessContext,
    *,
    secret: str,
    data_revision: int,
    source_type: str | None = None,
    object_id: UUID | None = None,
    dimension: str | None = None,
    q: str | None = None,
    status: str | None = "active",
    limit: int = 20,
    cursor: str | None = None,
    from_time: datetime | None = None,
    to_time: datetime | None = None,
) -> dict[str, Any]:
    filters = {
        "source_type": source_type,
        "object_id": str(object_id) if object_id else None,
        "dimension": dimension,
        "q": q,
        "status": status,
        "from": from_time.isoformat() if from_time else None,
        "to": to_time.isoformat() if to_time else None,
    }
    fingerprint = filter_fingerprint(filters)

    after_updated: str | None = None
    after_id: str | None = None
    if cursor:
        payload = decode_cursor(
            secret,
            cursor,
            owner_id=str(ctx.owner_id),
            filter_fingerprint=fingerprint,
            data_revision=data_revision,
        )
        after_updated = payload.get("updated_at")
        after_id = payload.get("id")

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
    rows = list(session.scalars(stmt).all())

    filtered: list[Endorsement] = []
    for row in rows:
        if dimension and dimension not in {v.dimension_key for v in row.values}:
            continue
        if from_time or to_time:
            if row.occurred_at is None:
                continue
            if from_time and row.occurred_at < from_time:
                continue
            if to_time and row.occurred_at >= to_time:
                continue
        if q:
            obj = session.get(ObjectRow, row.object_id)
            hay = " ".join(
                [
                    (obj.title or "") if obj else "",
                    (obj.url or "") if obj else "",
                    row.reason or "",
                ]
            ).lower()
            if q.lower() not in hay:
                continue
        filtered.append(row)

    if after_updated and after_id:
        start = 0
        found = False
        for idx, row in enumerate(filtered):
            if row.updated_at.isoformat() == after_updated and row.id == after_id:
                start = idx + 1
                found = True
                break
        if not found:
            from unilike.api.cursors import InvalidCursor

            raise InvalidCursor("Cursor no longer matches result set")
        filtered = filtered[start:]

    page = filtered[:limit]
    items = []
    for row in page:
        obj = session.get(ObjectRow, row.object_id)
        if obj is None:
            continue
        items.append(endorsement_json(row, obj))

    next_cursor = None
    if len(filtered) > limit and page:
        last = page[-1]
        next_cursor = sign_cursor(
            secret,
            {
                "owner_id": str(ctx.owner_id),
                "filters": fingerprint,
                "rev": data_revision,
                "updated_at": last.updated_at.isoformat(),
                "id": last.id,
            },
        )

    return {
        "items": items,
        "next_cursor": next_cursor,
        "as_of": utcnow().isoformat().replace("+00:00", "Z"),
    }
