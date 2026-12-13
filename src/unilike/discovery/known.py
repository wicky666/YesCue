"""Build the owner's known object set (stars + active endorsements)."""

from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from unilike.db.models import Endorsement, ObjectRow
from unilike.identity.context import AccessContext


@dataclass(frozen=True)
class KnownSet:
    object_ids: frozenset[str]
    github_repo_ids: frozenset[str]
    full_names: frozenset[str]


def build_known_set(session: Session, ctx: AccessContext) -> KnownSet:
    rows = list(
        session.scalars(
            select(Endorsement).where(
                Endorsement.owner_id == str(ctx.owner_id),
                Endorsement.status == "active",
            )
        ).all()
    )
    object_ids = {row.object_id for row in rows}
    github_repo_ids: set[str] = set()
    full_names: set[str] = set()
    if object_ids:
        objects = session.scalars(select(ObjectRow).where(ObjectRow.id.in_(object_ids))).all()
        for obj in objects:
            if obj.external_id:
                github_repo_ids.add(str(obj.external_id))
            meta = obj.object_metadata or {}
            full_name = meta.get("full_name")
            if full_name:
                full_names.add(str(full_name).lower())
            # Also exclude by canonical github URL path when present.
            if obj.url:
                url = obj.url.lower().rstrip("/")
                if "github.com/" in url:
                    path = url.split("github.com/", 1)[1]
                    parts = [p for p in path.split("/") if p]
                    if len(parts) >= 2:
                        full_names.add(f"{parts[0]}/{parts[1]}")
    return KnownSet(
        object_ids=frozenset(object_ids),
        github_repo_ids=frozenset(github_repo_ids),
        full_names=frozenset(full_names),
    )
