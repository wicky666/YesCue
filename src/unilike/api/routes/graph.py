"""Value graph route."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from unilike.api.deps import get_db, web_context
from unilike.graph.service import GraphService
from unilike.identity.context import AccessContext

router = APIRouter(tags=["graph"])


@router.get("/graph")
def get_graph(
    ctx: AccessContext = Depends(web_context),
    db: Session = Depends(get_db),
    min_similarity: float = Query(default=0.05, ge=0.0, le=1.0),
    object_limit: int = Query(default=60, ge=8, le=120),
) -> dict[str, Any]:
    """Bipartite person–object graph plus early (unseen) candidates. No LLM."""
    return GraphService(db).get_graph(
        ctx,
        min_similarity=min_similarity,
        object_limit=object_limit,
    )
