"""Object registry: GitHub stable keys, aliases, and web URLs."""

from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from yescue.db.models import ObjectAlias, ObjectRow
from yescue.domain_errors import Conflict, InvalidArgument, ObjectUnresolved
from yescue.objects.urls import NormalizedUrl, is_github_repository_root, normalize_http_url
from yescue.timeutil import utcnow


def github_canonical_key(repo_id: str | int) -> str:
    return f"github:repository:{repo_id}"


def github_full_name_alias(full_name: str) -> str:
    return f"github:full_name:{full_name.lower()}"


def web_canonical_key(normalized_url: str) -> str:
    return f"web:{normalized_url}"


class ObjectService:
    def __init__(self, session: Session) -> None:
        self.session = session

    def upsert_github_repository(
        self,
        *,
        repo_id: str | int,
        new_object_id: str | None = None,
        full_name: str,
        html_url: str,
        title: str | None = None,
        metadata: dict[str, Any] | None = None,
        observed_at: datetime | None = None,
    ) -> ObjectRow:
        key = github_canonical_key(repo_id)
        now = utcnow()
        obj = self.session.scalar(select(ObjectRow).where(ObjectRow.canonical_key == key))
        alias_key = github_full_name_alias(full_name)
        if obj is None:
            obj = ObjectRow(
                id=new_object_id or str(uuid4()),
                canonical_key=key,
                type="repository",
                source="github",
                external_id=str(repo_id),
                url=html_url,
                title=title or full_name,
                object_metadata=metadata or {},
                observed_at=observed_at or now,
                created_at=now,
            )
            self.session.add(obj)
            self.session.flush()
            self._open_alias(obj.id, alias_key, source="github", at=now)
            return obj

        obj.url = html_url
        obj.title = title or full_name
        if metadata is not None:
            obj.object_metadata = metadata
        obj.observed_at = observed_at or now
        self._ensure_current_alias(obj.id, alias_key, source="github", at=now)
        self.session.flush()
        return obj

    def rename_github_repository(
        self,
        *,
        repo_id: str | int,
        new_full_name: str,
        html_url: str,
        at: datetime | None = None,
    ) -> ObjectRow:
        obj = self.session.scalar(
            select(ObjectRow).where(ObjectRow.canonical_key == github_canonical_key(repo_id))
        )
        if obj is None:
            raise ObjectUnresolved(f"Unknown GitHub repository id {repo_id}")
        when = at or utcnow()
        new_alias = github_full_name_alias(new_full_name)
        self._ensure_current_alias(obj.id, new_alias, source="github", at=when)
        obj.url = html_url
        obj.title = new_full_name
        self.session.flush()
        return obj

    def register_web_url(self, raw_url: str, *, title: str | None = None) -> ObjectRow:
        normalized = normalize_http_url(raw_url)
        if is_github_repository_root(normalized):
            raise ObjectUnresolved(
                "GitHub repository root URLs must be imported by stable repository id"
            )
        key = web_canonical_key(normalized.normalized)
        existing = self.session.scalar(select(ObjectRow).where(ObjectRow.canonical_key == key))
        if existing is not None:
            return existing
        now = utcnow()
        obj = ObjectRow(
            id=str(uuid4()),
            canonical_key=key,
            type="url",
            source="web",
            external_id=None,
            url=normalized.original,
            title=title,
            object_metadata={"normalized_url": normalized.normalized},
            observed_at=now,
            created_at=now,
        )
        self.session.add(obj)
        self.session.flush()
        self._open_alias(obj.id, key, source="web", at=now)
        return obj

    def resolve_alias(self, alias_key: str) -> ObjectRow:
        alias = self.session.scalar(
            select(ObjectAlias).where(
                ObjectAlias.alias_key == alias_key,
                ObjectAlias.valid_until.is_(None),
            )
        )
        if alias is None:
            raise ObjectUnresolved(f"No current mapping for {alias_key}")
        obj = self.session.get(ObjectRow, alias.object_id)
        if obj is None:
            raise ObjectUnresolved(f"Missing object for alias {alias_key}")
        return obj

    def _open_alias(self, object_id: str, alias_key: str, *, source: str, at: datetime) -> None:
        conflict = self.session.scalar(
            select(ObjectAlias).where(
                ObjectAlias.alias_key == alias_key,
                ObjectAlias.valid_until.is_(None),
            )
        )
        if conflict is not None:
            if conflict.object_id == object_id:
                return
            raise Conflict(
                f"Alias {alias_key} is already bound to another object; refuse auto-merge"
            )
        self.session.add(
            ObjectAlias(
                id=str(uuid4()),
                object_id=object_id,
                alias_key=alias_key,
                source=source,
                valid_from=at,
                valid_until=None,
            )
        )
        self.session.flush()

    def _ensure_current_alias(
        self, object_id: str, alias_key: str, *, source: str, at: datetime
    ) -> None:
        current_for_key = self.session.scalar(
            select(ObjectAlias).where(
                ObjectAlias.alias_key == alias_key,
                ObjectAlias.valid_until.is_(None),
            )
        )
        if current_for_key is not None and current_for_key.object_id != object_id:
            # Old name reused by a different repository id: close foreign mapping.
            current_for_key.valid_until = at
            self.session.flush()
        # Close other current aliases for this object that differ.
        open_aliases = self.session.scalars(
            select(ObjectAlias).where(
                ObjectAlias.object_id == object_id,
                ObjectAlias.valid_until.is_(None),
            )
        ).all()
        for alias in open_aliases:
            if alias.alias_key != alias_key:
                alias.valid_until = at
        self._open_alias(object_id, alias_key, source=source, at=at)
