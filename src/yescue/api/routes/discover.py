"""Discover routes: personal match and collaborative filtering."""

from __future__ import annotations

from typing import Any, Literal

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.orm import Session

from yescue.api.deps import get_db, web_context
from yescue.discovery.dispatch import discover
from yescue.api.routes.github_import import _client_factory
from yescue.identity.context import AccessContext

router = APIRouter(tags=["discover"])


@router.get("/discover")
def get_discover(
    request: Request,
    ctx: AccessContext = Depends(web_context),
    db: Session = Depends(get_db),
    mode: Literal["auto", "personal", "collaborative"] = Query(default="auto"),
    limit: int = Query(default=10, ge=1, le=30),
    created_within_days: int | None = Query(default=30, ge=1, le=365),
    max_stars: int | None = Query(default=500, ge=1, le=100_000),
    min_score: float = Query(default=0.05, ge=0.0, le=1.0),
    prefer_indie: bool = Query(default=False),
    commercial_research: bool = Query(default=False),
    min_similarity: float = Query(default=0.05, ge=0.0, le=1.0),
) -> dict[str, Any]:
    return discover(db,ctx,mode=mode,limit=limit,min_similarity=min_similarity,
                    created_within_days=created_within_days,max_stars=max_stars,min_score=min_score,
                    prefer_indie=prefer_indie,commercial_research=commercial_research,
                    client_factory=_client_factory(request))
