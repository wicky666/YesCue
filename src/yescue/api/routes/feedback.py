"""Owner-local feedback. No endorsement, identity or peer is inferred."""
from typing import Annotated, Literal
from fastapi import APIRouter, Depends, Path, Response
from pydantic import BaseModel, ConfigDict
from sqlalchemy import select
from sqlalchemy.dialects.sqlite import insert
from sqlalchemy.orm import Session

from yescue.api.deps import get_db, web_context
from yescue.db.models import DiscoveryFeedback as Feedback
from yescue.identity.context import AccessContext
from yescue.timeutil import utcnow

router = APIRouter(tags=["feedback"])
RepoId = Annotated[str, Path(pattern=r"^[1-9][0-9]{0,23}$")]


class Mark(BaseModel):
    model_config = ConfigDict(extra="forbid")
    kind: Literal["known", "irrelevant", "later"]


@router.get("/feedback")
def list_feedback(ctx: AccessContext = Depends(web_context), db: Session = Depends(get_db)):
    rows = db.scalars(select(Feedback).where(Feedback.owner_id == str(ctx.owner_id))
                      .order_by(Feedback.updated_at.desc()))
    return {"items":[dict(github_repo_id=row.github_repo_id, kind=row.kind,
                          updated_at=row.updated_at) for row in rows]}


@router.put("/feedback/{repo_id}", status_code=204)
def mark(repo_id: RepoId, body: Mark, ctx: AccessContext = Depends(web_context),
         db: Session = Depends(get_db)):
    values = dict(kind=body.kind, updated_at=utcnow())
    db.execute(insert(Feedback).values(owner_id=str(ctx.owner_id), github_repo_id=repo_id,
               **values).on_conflict_do_update(index_elements=["owner_id","github_repo_id"],
                                                set_=values))
    return Response(status_code=204)


@router.delete("/feedback/{repo_id}", status_code=204)
def unmark(repo_id: RepoId, ctx: AccessContext = Depends(web_context), db: Session = Depends(get_db)):
    row = db.get(Feedback, (str(ctx.owner_id),repo_id))
    if row:
        db.delete(row)
    return Response(status_code=204)
