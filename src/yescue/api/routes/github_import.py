"""GitHub account preview and import routes."""

from __future__ import annotations

from typing import Any, Callable
from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends, Request
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from yescue.api.deps import get_db, web_context
from yescue.db.engine import reserve_write
from yescue.db.models import ImportRun
from yescue.domain_errors import Busy, Conflict
from yescue.github.client import GitHubClient
from yescue.github.import_service import StarImportService
from yescue.identity.context import AccessContext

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
    background: BackgroundTasks,
    request: Request,
    ctx: AccessContext = Depends(web_context),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    client = _client_factory(request)()
    try:
        preview = client.preview_account()
        if preview.github_user_id != body.confirmed_subject:
            raise Conflict("confirmed_subject does not match token user")

        reserve_write(db)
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
            run = svc.start(owner_id=str(ctx.owner_id), force_interrupt_stale=False)
        except Busy:
            raise
        run.scope = f"public_stars:{body.idempotency_key}"
        db.flush()
        db.commit()
        background.add_task(_process_import, request.app.state.yescue.session_factory,
                            _client_factory(request), run.id, str(ctx.owner_id), body.confirmed_subject)
        return {"run_id": run.id, "status": "queued"}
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


def _process_import(sessions, client_factory, run_id, owner_id, subject):
    # In-process task, separate SQL session. One active run per owner.
    with sessions() as db:
        client = client_factory()
        try:
            StarImportService(db, client).run(run_id, owner_id=owner_id, subject=subject)
            db.commit()
        except Exception:
            db.rollback()
            row = db.get(ImportRun, run_id)
            if row and row.status in ("queued", "running"):
                StarImportService(db, client)._fail(row, "INTERNAL", partial=bool(row.page))
                db.commit()
        finally:
            client.close()
