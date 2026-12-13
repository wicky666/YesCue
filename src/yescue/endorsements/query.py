"""Shared endorsement search used by REST and MCP."""

from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from yescue.api.cursors import decode_cursor, filter_fingerprint, sign_cursor
from yescue.api.serializers import endorsement_json
from yescue.db.models import Endorsement, EndorsementValue, ObjectRow
from yescue.identity.context import AccessContext
from yescue.timeutil import utcnow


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
    if dimension:
        stmt = stmt.where(Endorsement.values.any(EndorsementValue.dimension_key == dimension))
    if from_time:
        stmt = stmt.where(Endorsement.occurred_at >= from_time)
    if to_time:
        stmt = stmt.where(Endorsement.occurred_at < to_time)
    # Compare Unicode with Python semantics. Hydrate only the requested page.
    cols = [Endorsement.id, Endorsement.updated_at]
    if q:
        stmt = stmt.join(ObjectRow, ObjectRow.id == Endorsement.object_id)
        cols.extend([ObjectRow.title, ObjectRow.url, Endorsement.reason])
    ids = []
    found = not (after_updated and after_id)
    needle = q.lower() if q else None
    projected = stmt.with_only_columns(*cols)
    if not needle and found:
        projected = projected.limit(limit + 1)
    for hit in session.execute(projected.execution_options(yield_per=256)):
        if needle and needle not in " ".join(v or "" for v in hit[2:]).lower():
            continue
        if not found:
            found = hit.updated_at.isoformat() == after_updated and hit.id == after_id
            continue
        ids.append(hit.id)
        if len(ids) > limit:
            break
    if not found:
        from yescue.api.cursors import InvalidCursor
        raise InvalidCursor("Cursor no longer matches result set")
    page = []
    items = []
    if not q:
        stmt = stmt.join(ObjectRow, ObjectRow.id == Endorsement.object_id)
    stmt = stmt.add_columns(ObjectRow).where(Endorsement.id.in_(ids[:limit]))
    for row, obj in session.execute(stmt):
        page.append(row)
        items.append(endorsement_json(row, obj))

    next_cursor = None
    if len(ids) > limit and page:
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
