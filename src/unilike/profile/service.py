"""profile-v1 aggregation."""

from __future__ import annotations

from collections import defaultdict
from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from unilike.db.models import Endorsement, ObjectRow
from unilike.identity.context import AccessContext
from unilike.timeutil import ensure_utc, utcnow


class ProfileService:
    def __init__(self, session: Session) -> None:
        self.session = session

    def get_profile(
        self,
        ctx: AccessContext,
        *,
        source_type: str | None = None,
        from_time: datetime | None = None,
        to_time: datetime | None = None,
    ) -> dict[str, Any]:
        stmt = (
            select(Endorsement)
            .where(
                Endorsement.owner_id == str(ctx.owner_id),
                Endorsement.status == "active",
            )
            .options(selectinload(Endorsement.values))
        )
        if source_type:
            stmt = stmt.where(Endorsement.source_type == source_type)
        rows = list(self.session.scalars(stmt).all())

        windowed: list[Endorsement] = []
        use_window = from_time is not None or to_time is not None
        for row in rows:
            if use_window:
                if row.occurred_at is None:
                    continue
                occurred = ensure_utc(row.occurred_at)
                if from_time is not None and occurred < ensure_utc(from_time):
                    continue
                if to_time is not None and occurred >= ensure_utc(to_time):
                    continue
            windowed.append(row)

        # Deduplicate by object_id (any active source keeps the object).
        by_object: dict[str, Endorsement] = {}
        for row in windowed:
            prev = by_object.get(row.object_id)
            if prev is None:
                by_object[row.object_id] = row
                continue
            # Keep the one with latest occurred_at for month calc preference.
            if (row.occurred_at or datetime.min) > (prev.occurred_at or datetime.min):
                by_object[row.object_id] = row

        object_ids = list(by_object.keys())
        objects = {
            o.id: o
            for o in self.session.scalars(
                select(ObjectRow).where(ObjectRow.id.in_(object_ids))
            ).all()
        } if object_ids else {}

        topic_counts: dict[str, set[str]] = defaultdict(set)
        language_counts: dict[str, set[str]] = defaultdict(set)
        month_counts: dict[str, set[str]] = defaultdict(set)
        source_counts: dict[str, int] = defaultdict(int)
        dimension_counts: dict[str, int] = defaultdict(int)
        sample_count = 0
        missing_topics = 0
        missing_language = 0
        for row in windowed:
            source_counts[row.source_type] += 1
            for value in row.values:
                dimension_counts[value.dimension_key] += 1

        for object_id, row in by_object.items():
            obj = objects.get(object_id)
            if obj is None or obj.type != "repository":
                continue
            sample_count += 1
            meta = obj.object_metadata or {}
            topics = meta.get("topics") or []
            if not topics:
                missing_topics += 1
            else:
                for topic in topics:
                    key = str(topic).lower()
                    topic_counts[key].add(object_id)
            language = meta.get("language")
            if not language:
                missing_language += 1
            else:
                language_counts[str(language)].add(object_id)

            if row.occurred_at is None:
                month_counts["unknown"].add(object_id)
            else:
                occurred = ensure_utc(row.occurred_at)
                month_counts[occurred.strftime("%Y-%m")].add(object_id)

        def buckets(mapping: dict[str, set[str]]) -> list[dict[str, Any]]:
            items = []
            for key, ids in mapping.items():
                evidence = sorted(ids)[:3]
                items.append(
                    {
                        "key": key,
                        "count": len(ids),
                        "evidence_object_ids": evidence,
                    }
                )
            items.sort(key=lambda b: (-b["count"], b["key"]))
            return items

        def count_rows(mapping: dict[str, int]) -> list[dict[str, Any]]:
            items = [{"key": key, "count": count} for key, count in mapping.items()]
            items.sort(key=lambda b: (-b["count"], b["key"]))
            return items

        return {
            "algorithm_version": "profile-v1",
            "as_of": utcnow().isoformat().replace("+00:00", "Z"),
            "data_scope": "private",
            "sample_count": sample_count,
            "endorsement_count": len(windowed),
            "missing_topics": missing_topics,
            "missing_language": missing_language,
            "topics": buckets(topic_counts),
            "languages": buckets(language_counts),
            "months": buckets(month_counts),
            "source_counts": count_rows(source_counts),
            "dimension_counts": count_rows(dimension_counts),
        }
