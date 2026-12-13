"""Star import batches: mutex, per-page commit, cancel, reconcile."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from yescue.db.models import Endorsement, Identity, ImportRun, ObjectRow
from yescue.domain_errors import Busy, Conflict, NotFound
from yescue.github.client import AccountPreview, GitHubClient
from yescue.github.errors import GitHubAuthError, GitHubClientError, MissingCredentialError
from yescue.github.parse import ParsedStar
from yescue.identity.service import IdentityService
from yescue.objects.service import ObjectService
from yescue.timeutil import utcnow

PROVIDER = "github"
SCOPE_PUBLIC_STARS = "public_stars"
EMPTY_COUNTS: dict[str, int] = {
    "seen": 0,
    "created": 0,
    "updated": 0,
    "unchanged": 0,
    "skipped": 0,
    "revoked": 0,
    "unresolved": 0,
}


@dataclass
class ImportProgress:
    run_id: str
    status: str
    page: int
    counts: dict[str, int]
    error_code: str | None
    retry_at: datetime | None
    started_at: datetime
    finished_at: datetime | None


@dataclass
class _CancelFlag:
    value: bool = False


class StarImportService:
    def __init__(self, session: Session, client: GitHubClient) -> None:
        self.session = session
        self.client = client
        self.identity = IdentityService(session)
        self.objects = ObjectService(session)
        self._cancel_flags: dict[str, _CancelFlag] = {}

    def preview(self) -> AccountPreview:
        return self.client.preview_account()

    def start(
        self,
        *,
        owner_id: str,
        force_interrupt_stale: bool = True,
    ) -> ImportRun:
        if force_interrupt_stale:
            self._interrupt_stale(owner_id)
        existing = self.session.scalar(
            select(ImportRun).where(
                ImportRun.owner_id == owner_id,
                ImportRun.provider == PROVIDER,
                ImportRun.status.in_(("queued", "running")),
            )
        )
        if existing is not None:
            raise Busy("A GitHub import is already active")

        importer = self._importer_identity(owner_id)
        run = ImportRun(
            id=str(uuid4()),
            owner_id=owner_id,
            actor_id=importer.id,
            provider=PROVIDER,
            scope=SCOPE_PUBLIC_STARS,
            status="queued",
            page=0,
            counts=dict(EMPTY_COUNTS),
            error_code=None,
            retry_at=None,
            started_at=utcnow(),
            finished_at=None,
        )
        self.session.add(run)
        try:
            self.session.flush()
        except IntegrityError as exc:
            self.session.rollback()
            raise Busy("A GitHub import is already active") from exc
        self._cancel_flags[run.id] = _CancelFlag(False)
        return run

    def cancel(self, run_id: str, *, owner_id: str) -> ImportRun:
        run = self._get_run(run_id, owner_id)
        if run.status in {"succeeded", "failed", "cancelled", "partial", "interrupted"}:
            return run
        flag = self._cancel_flags.get(run.id)
        if flag is not None:
            flag.value = True
        run.status = "cancelled"
        run.finished_at = utcnow()
        self.session.flush()
        return run

    def get_progress(self, run_id: str, *, owner_id: str) -> ImportProgress:
        run = self._get_run(run_id, owner_id)
        return ImportProgress(
            run_id=run.id,
            status=run.status,
            page=run.page,
            counts=dict(run.counts or {}),
            error_code=run.error_code,
            retry_at=run.retry_at,
            started_at=run.started_at,
            finished_at=run.finished_at,
        )

    def run(
        self,
        run_id: str,
        *,
        owner_id: str,
        per_page: int = 100,
        reconcile: bool = True,
        subject: str | None = None,
    ) -> ImportRun:
        run = self._get_run(run_id, owner_id)
        if run.status == "cancelled":
            return run
        if run.status not in {"queued", "running"}:
            raise Conflict(f"Import run is {run.status}")

        seen_ids: set[str] = set()
        wrote_any = False
        cancel_flag = self._cancel_flags.setdefault(run.id, _CancelFlag(False))

        try:
            preview = self.client.preview_account()
            if subject is not None and preview.github_user_id != subject:
                raise GitHubAuthError("Account changed since confirmation")
            if self._is_cancelled(run_id):
                return run
            self._ensure_github_identity(owner_id, preview)
            run.status = "running"
            self.session.commit()

            for page_index, stars, _url in self.client.iter_starred_pages(
                per_page=per_page,
                cancel_check=lambda: cancel_flag.value or self._is_cancelled(run.id),
            ):
                if cancel_flag.value or self._is_cancelled(run.id):
                    run.status = "cancelled"
                    run.finished_at = utcnow()
                    self.session.flush()
                    return run

                page_counts = self._commit_page(
                    run=run,
                    owner_id=owner_id,
                    stars=stars,
                    seen_ids=seen_ids,
                )
                if page_counts["created"] or page_counts["updated"]:
                    wrote_any = True
                run.page = page_index
                self.session.flush()
                self.session.commit()
                # refresh after commit
                run = self._get_run(run_id, owner_id)
                cancel_flag = self._cancel_flags.setdefault(run.id, _CancelFlag(False))

            if cancel_flag.value or self._is_cancelled(run.id):
                run.status = "cancelled"
                run.finished_at = utcnow()
                self.session.flush()
                return run

            if reconcile:
                revoked, unresolved = self._reconcile_missing(
                    run=run,
                    owner_id=owner_id,
                    seen_ids=seen_ids,
                )
                if run.status in ("cancelled", "interrupted"):
                    return run
                counts = dict(run.counts)
                counts["revoked"] = int(counts.get("revoked", 0)) + revoked
                counts["unresolved"] = int(counts.get("unresolved", 0)) + unresolved
                run.counts = counts

            run.status = "succeeded"
            run.finished_at = utcnow()
            self.session.flush()
            return run
        except MissingCredentialError:
            return self._fail(run, "MISSING_CREDENTIAL", partial=wrote_any)
        except GitHubAuthError:
            return self._fail(run, "UNAUTHENTICATED", partial=wrote_any)
        except GitHubClientError as exc:
            if hasattr(exc, "retry_after"):
                from datetime import timedelta
                run.retry_at = utcnow() + timedelta(seconds=exc.retry_after)
            code = getattr(exc, "code", None)
            error_code = code.value if code is not None else "GITHUB_ERROR"
            return self._fail(run, error_code, partial=wrote_any)
        except Exception:
            self.session.rollback()
            return self._fail(run, "INTERNAL", partial=wrote_any)

    def _commit_page(
        self,
        *,
        run: ImportRun,
        owner_id: str,
        stars: list[ParsedStar],
        seen_ids: set[str],
    ) -> dict[str, int]:
        importer = self._importer_identity(owner_id)
        github_actor = self.session.scalar(
            select(Identity).where(
                Identity.owner_id == owner_id,
                Identity.type == "github",
            )
        )
        actor_id = github_actor.id if github_actor else importer.id
        counts = dict(run.counts or EMPTY_COUNTS)
        page_delta = dict(EMPTY_COUNTS)

        for star in stars:
            counts["seen"] = int(counts.get("seen", 0)) + 1
            page_delta["seen"] += 1
            if star.skipped_reason:
                counts["skipped"] = int(counts.get("skipped", 0)) + 1
                page_delta["skipped"] += 1
                continue
            seen_ids.add(star.repo_id)
            obj = self.objects.upsert_github_repository(
                repo_id=star.repo_id,
                full_name=star.full_name,
                html_url=star.html_url,
                title=star.full_name,
                metadata=star.metadata,
                observed_at=utcnow(),
            )
            existing = self.session.scalar(
                select(Endorsement)
                .where(
                    Endorsement.owner_id == owner_id,
                    Endorsement.object_id == obj.id,
                    Endorsement.source_type == "native_star",
                )
                .options(selectinload(Endorsement.values))
            )
            now = utcnow()
            if existing is None:
                row = Endorsement(
                    id=str(uuid4()),
                    owner_id=owner_id,
                    actor_id=actor_id,
                    writer_id=importer.id,
                    object_id=obj.id,
                    source_type="native_star",
                    source_event_id=None,
                    reason=None,
                    visibility="private",
                    status="active",
                    occurred_at=star.starred_at,
                    imported_at=now,
                    last_seen_run_id=run.id,
                    created_at=now,
                    updated_at=now,
                    version=1,
                )
                self.session.add(row)
                counts["created"] = int(counts.get("created", 0)) + 1
                page_delta["created"] += 1
            else:
                changed = False
                if existing.status == "revoked":
                    existing.status = "active"
                    existing.occurred_at = star.starred_at
                    existing.imported_at = now
                    existing.version += 1
                    changed = True
                existing.last_seen_run_id = run.id
                existing.updated_at = now
                if changed:
                    counts["updated"] = int(counts.get("updated", 0)) + 1
                    page_delta["updated"] += 1
                else:
                    counts["unchanged"] = int(counts.get("unchanged", 0)) + 1
                    page_delta["unchanged"] += 1
        run.counts = counts
        self.session.flush()
        return page_delta

    def _reconcile_missing(
        self,
        *,
        run: ImportRun,
        owner_id: str,
        seen_ids: set[str],
    ) -> tuple[int, int]:
        """
        Only after a clean full scan. Confirm missing native stars before revoke.
        Returns (revoked, unresolved).
        """
        natives = list(
            self.session.scalars(
                select(Endorsement)
                .where(
                    Endorsement.owner_id == owner_id,
                    Endorsement.source_type == "native_star",
                    Endorsement.status == "active",
                )
                .options(selectinload(Endorsement.values))
            ).all()
        )
        to_revoke: list[Endorsement] = []
        unresolved = 0
        for row in natives:
            obj = self.session.get(ObjectRow, row.object_id)
            if obj is None or obj.external_id is None:
                unresolved += 1
                continue
            if obj.external_id in seen_ids:
                continue
            # Confirm public reachability before treating star 404 as unstar.
            repo = self.client.get_repository(obj.external_id)
            if repo is None:
                unresolved += 1
                continue
            if bool(repo.get("private")):
                unresolved += 1
                continue
            owner_login = (
                (repo.get("owner") or {}).get("login")
                if isinstance(repo.get("owner"), dict)
                else None
            )
            name = repo.get("name")
            if not owner_login or not name:
                unresolved += 1
                continue
            if self.client.check_starred(str(owner_login), str(name)):
                continue
            to_revoke.append(row)

        revoked = 0
        now = utcnow()
        if self._is_cancelled(run.id):
            return 0, 0
        for row in to_revoke:
            row.status = "revoked"
            row.version += 1
            row.updated_at = now
            row.last_seen_run_id = run.id
            revoked += 1
        self.session.flush()
        return revoked, unresolved

    def _ensure_github_identity(self, owner_id: str, preview: AccountPreview) -> Identity:
        existing = self.session.scalar(
            select(Identity).where(
                Identity.owner_id == owner_id,
                Identity.type == "github",
            )
        )
        if existing is None:
            identity = Identity(
                id=str(uuid4()),
                owner_id=owner_id,
                type="github",
                provider="github",
                provider_subject=preview.github_user_id,
                created_at=utcnow(),
            )
            self.session.add(identity)
            self.session.flush()
            return identity
        if existing.provider_subject != preview.github_user_id:
            raise GitHubAuthError(
                "GitHub account switched; refuse import for mismatched user id"
            )
        return existing

    def _importer_identity(self, owner_id: str) -> Identity:
        row = self.session.scalar(
            select(Identity).where(
                Identity.owner_id == owner_id,
                Identity.provider == "internal",
                Identity.provider_subject == "github-import",
            )
        )
        if row is None:
            raise NotFound("Import service identity missing; bootstrap owner first")
        return row

    def _get_run(self, run_id: str, owner_id: str) -> ImportRun:
        run = self.session.get(ImportRun, run_id)
        if run is None or run.owner_id != owner_id:
            raise NotFound("Import run not found")
        return run

    def _is_cancelled(self, run_id: str) -> bool:
        run = self.session.get(ImportRun, run_id, populate_existing=True)
        return run is None or run.status in ("cancelled", "interrupted")

    def _interrupt_stale(self, owner_id: str) -> None:
        rows = self.session.scalars(
            select(ImportRun).where(
                ImportRun.owner_id == owner_id,
                ImportRun.provider == PROVIDER,
                ImportRun.status.in_(("queued", "running")),
            )
        ).all()
        for row in rows:
            row.status = "interrupted"
            row.finished_at = utcnow()
        if rows:
            self.session.flush()

    def _fail(self, run: ImportRun, error_code: str, *, partial: bool = False) -> ImportRun:
        status = self.session.scalar(select(ImportRun.status).where(ImportRun.id == run.id))
        if status in ("cancelled", "interrupted"):
            self.session.refresh(run)
            return run
        run.status = "partial" if partial else "failed"
        run.error_code = error_code
        run.finished_at = utcnow()
        self.session.flush()
        return run
