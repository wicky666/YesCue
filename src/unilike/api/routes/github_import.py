"""GitHub account preview and import routes."""

from __future__ import annotations

from typing import Any, Callable
from uuid import UUID

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from unilike.api.deps import get_db, web_context
from unilike.db.models import ImportRun
from unilike.domain_errors import Busy, Conflict
from unilike.github.client import GitHubClient
from unilike.github.import_service import StarImportService
from unilike.identity.context import AccessContext

router = APIRouter(tags=["github"])


class ImportBody(BaseModel):
    model_config = ConfigDict(extra="forbid")

    idempotency_key: UUID
    confirmed_subject: str = Field(min_length=1)


def _client_factory(request: Request) -> Callable[[], GitHubClient]:
    factory = getattr(request.app.state, "github_client_factory", None)
    if factory is None:
        return GitHubClient
    return factory


@router.get("/github/account")
def github_account(
    request: Request,
    ctx: AccessContext = Depends(web_context),
) -> dict[str, Any]:
    _ = ctx
    client = _client_factory(request)()
    try:
        preview = client.preview_account()
    finally:
        client.close()
    return {
        "login": preview.login,
        "provider_subject": preview.github_user_id,
        "scope": list(preview.scopes) or ["public_repositories"],
    }


@router.post("/imports/github", status_code=202)
def start_github_import(
    body: ImportBody,
    request: Request,
    ctx: AccessContext = Depends(web_context),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    client = _client_factory(request)()
    try:
        preview = client.preview_account()
        if preview.github_user_id != body.confirmed_subject:
            raise Conflict("confirmed_subject does not match token user")

        existing = db.scalar(
            select(ImportRun).where(
                ImportRun.owner_id == str(ctx.owner_id),
                ImportRun.provider == "github",
                ImportRun.scope == f"public_stars:{body.idempotency_key}",
            )
        )
        if existing is not None:
            return {"run_id": existing.id, "status": existing.status}

        svc = StarImportService(db, client)
        try:
            run = svc.start(owner_id=str(ctx.owner_id))
        except Busy:
            raise
        run.scope = f"public_stars:{body.idempotency_key}"
        db.flush()
        finished = svc.run(run.id, owner_id=str(ctx.owner_id))
        return {"run_id": finished.id, "status": finished.status}
    finally:
        client.close()


@router.get("/imports/github/{run_id}")
def get_import(
    run_id: UUID,
    request: Request,
    ctx: AccessContext = Depends(web_context),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    client = _client_factory(request)()
    try:
        svc = StarImportService(db, client)
        progress = svc.get_progress(str(run_id), owner_id=str(ctx.owner_id))
    finally:
        client.close()
    return {
        "run_id": progress.run_id,
        "status": progress.status,
        "page": progress.page,
        "counts": progress.counts,
        "error_code": progress.error_code,
        "retry_at": progress.retry_at.isoformat().replace("+00:00", "Z")
        if progress.retry_at
        else None,
        "started_at": progress.started_at.isoformat().replace("+00:00", "Z"),
        "finished_at": progress.finished_at.isoformat().replace("+00:00", "Z")
        if progress.finished_at
        else None,
    }


@router.post("/imports/github/{run_id}/cancel")
def cancel_import(
    run_id: UUID,
    request: Request,
    ctx: AccessContext = Depends(web_context),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    client = _client_factory(request)()
    try:
        svc = StarImportService(db, client)
        run = svc.cancel(str(run_id), owner_id=str(ctx.owner_id))
    finally:
        client.close()
    return {"run_id": run.id, "status": run.status}
