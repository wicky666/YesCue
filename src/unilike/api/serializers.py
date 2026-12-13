"""Map ORM rows to API/MCP JSON shapes."""

from __future__ import annotations

from typing import Any

from unilike.db.models import Endorsement, ObjectRow


def object_json(obj: ObjectRow) -> dict[str, Any]:
    return {
        "object_id": obj.id,
        "type": obj.type,
        "url": obj.url,
        "title": obj.title,
        "observed_at": obj.observed_at.isoformat().replace("+00:00", "Z")
        if obj.observed_at
        else None,
    }


def endorsement_json(row: Endorsement, obj: ObjectRow) -> dict[str, Any]:
    return {
        "endorsement_id": row.id,
        "object": object_json(obj),
        "source_type": row.source_type,
        "dimensions": sorted(v.dimension_key for v in row.values),
        "reason": row.reason,
        "visibility": row.visibility,
        "status": row.status,
        "version": row.version,
        "occurred_at": row.occurred_at.isoformat().replace("+00:00", "Z")
        if row.occurred_at
        else None,
        "imported_at": row.imported_at.isoformat().replace("+00:00", "Z")
        if row.imported_at
        else None,
        "updated_at": row.updated_at.isoformat().replace("+00:00", "Z"),
    }


def endorse_result_json(row: Endorsement, *, replayed: bool) -> dict[str, Any]:
    return {
        "endorsement_id": row.id,
        "result_version": row.version,
        "status": row.status,
        "replayed": replayed,
    }
