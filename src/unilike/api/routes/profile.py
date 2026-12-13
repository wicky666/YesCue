"""Profile route."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from unilike.api.deps import get_db, web_context
from unilike.identity.context import AccessContext
from unilike.profile import ProfileService

router = APIRouter(tags=["profile"])


@router.get("/profile")
def get_profile(
    ctx: AccessContext = Depends(web_context),
    db: Session = Depends(get_db),
    source_type: str | None = None,
    from_: datetime | None = Query(default=None, alias="from"),
    to: datetime | None = None,
) -> dict[str, Any]:
    return ProfileService(db).get_profile(
        ctx,
        source_type=source_type,
        from_time=from_,
        to_time=to,
    )
