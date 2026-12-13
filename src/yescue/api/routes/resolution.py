"""Short-lived, owner-bound verification. No database writes until endorsement."""
from dataclasses import dataclass
from threading import Lock
from time import monotonic
from uuid import uuid4

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from yescue.api.deps import get_db, web_context
from yescue.api.routes.github_import import _client_factory
from yescue.db.models import Endorsement, ObjectAlias, ObjectRow
from yescue.domain_errors import Conflict, ObjectUnresolved
from yescue.identity.context import AccessContext
from yescue.objects.service import ObjectService, github_canonical_key, github_full_name_alias
from yescue.timeutil import utcnow

router = APIRouter(tags=["objects"])


class Lookup(BaseModel):
    model_config = ConfigDict(extra="forbid")
    full_name: str = Field(min_length=3, max_length=140)
    expected_repo_id: str | None = Field(default=None, pattern=r"^[0-9]{1,24}$")


@dataclass(frozen=True)
class Verified:
    repo_id: str
    name: str
    metadata: dict
    expires: float


class Resolutions:
    def __init__(self):
        self.items: dict[tuple[str,str], Verified] = {}
        self.lock = Lock()

    def remember(self, owner, obj, verified):
        with self.lock:
            for key in list(self.items):
                if self.items[key].expires <= monotonic():
                    self.items.pop(key)
            if obj is None:
                obj = next((oid for (who,oid),v in self.items.items()
                            if owner == who and v.repo_id == verified.repo_id), str(uuid4()))
            if len(self.items) >= 128:
                self.items.pop(next(iter(self.items)))
            self.items[owner, obj] = verified
            return obj

    def materialize(self, db, owner, oid):
        with self.lock:
            v = self.items.get((owner, oid))
        if not v or v.expires <= monotonic():
            if db.get(ObjectRow, oid) is None:
                raise ObjectUnresolved("Verify this repository again")
            return
        current = checked_id(db, v.name, v.repo_id)
        if current is not None and current != oid:
            raise Conflict("Repository identity changed. Verify again.")
        if current is None:
            ObjectService(db).upsert_github_repository(
                repo_id=v.repo_id, full_name=v.name, metadata=v.metadata,
                html_url=f"https://github.com/{v.name}", new_object_id=oid)


def checked_id(db, name, rid):
    previous = db.scalar(select(ObjectRow).join(ObjectAlias).where(
        ObjectAlias.alias_key == github_full_name_alias(name), ObjectAlias.valid_until.is_(None)))
    if previous and previous.external_id != rid:
        raise Conflict("This name now refers to another repository")
    return db.scalar(select(ObjectRow.id).where(ObjectRow.canonical_key == github_canonical_key(rid)))


@router.post("/objects/resolve-github")
def resolve(body: Lookup, request: Request, ctx: AccessContext = Depends(web_context),
            db: Session = Depends(get_db)):
    client = _client_factory(request)()
    try:
        repo = client.public_repository(body.full_name)
    finally:
        client.close()
    if not repo:
        raise ObjectUnresolved("Unable to verify public repository")
    rid, name = str(repo["id"]), repo["full_name"]
    if body.expected_repo_id and rid != body.expected_repo_id:
        raise Conflict("Repository identity changed. Refresh discovery.")
    oid = checked_id(db, name, rid)
    meta = {k:repo.get(k) for k in ("full_name","language","topics","description","stargazers_count")}
    if oid:
        ObjectService(db).upsert_github_repository(repo_id=rid, full_name=name,
            html_url=f"https://github.com/{name}", metadata=meta)
    oid = request.app.state.resolutions.remember(str(ctx.owner_id), oid,
        Verified(rid, name, meta, monotonic()+300))
    version = db.scalar(select(Endorsement.version).where(
        Endorsement.object_id == oid, Endorsement.owner_id == str(ctx.owner_id),
        Endorsement.source_type == "human_direct", Endorsement.status == "revoked"))
    return dict(object_id=oid, github_repo_id=rid, full_name=name, verified_at=utcnow(),
                revoked_version=version)
