"""P1-02.06 / P1-02.07 / P1-02.08 endorsement lifecycle."""

from __future__ import annotations

import json
from datetime import timedelta
from pathlib import Path
from uuid import UUID, uuid4

import pytest

from yescue.domain_errors import ApprovalRequired, Conflict, Forbidden
from yescue.endorsements import EndorsementService, WriteRequestService
from yescue.identity import IdentityService, Scope
from yescue.objects import ObjectService
from yescue.timeutil import utcnow


def test_create_update_same_content_and_stale_version(db_session, owner_web_context) -> None:
    ctx, _ = owner_web_context
    svc = EndorsementService(db_session)
    key = uuid4()
    row, replayed = svc.upsert_human(
        ctx,
        url="https://example.org/e1",
        dimensions=["worth_studying"],
        reason="first",
        expected_version=0,
        idempotency_key=key,
    )
    assert replayed is False
    assert row.version == 1

    same, replayed = svc.upsert_human(
        ctx,
        url="https://example.org/e1",
        dimensions=["worth_studying"],
        reason="first",
        expected_version=1,
        idempotency_key=uuid4(),
    )
    assert replayed is True
    assert same.version == 1

    with pytest.raises(Conflict):
        svc.upsert_human(
            ctx,
            url="https://example.org/e1",
            dimensions=["useful"],
            reason="stale",
            expected_version=0,
            idempotency_key=uuid4(),
        )

    updated, replayed = svc.upsert_human(
        ctx,
        url="https://example.org/e1",
        dimensions=["useful", "worth_studying"],
        reason="next",
        expected_version=1,
        idempotency_key=uuid4(),
    )
    assert replayed is False
    assert updated.version == 2
    assert sorted(v.dimension_key for v in updated.values) == ["useful", "worth_studying"]


def test_idempotent_replay_and_param_conflict(db_session, owner_web_context) -> None:
    ctx, _ = owner_web_context
    svc = EndorsementService(db_session)
    key = uuid4()
    first, _ = svc.upsert_human(
        ctx,
        url="https://example.org/idem",
        expected_version=0,
        idempotency_key=key,
    )
    again, replayed = svc.upsert_human(
        ctx,
        url="https://example.org/idem",
        expected_version=0,
        idempotency_key=key,
    )
    assert replayed is True
    assert again.id == first.id
    with pytest.raises(Conflict):
        svc.upsert_human(
            ctx,
            url="https://example.org/other",
            expected_version=0,
            idempotency_key=key,
        )


def test_revoke_restore_and_multi_source(db_session, owner_web_context) -> None:
    ctx, _ = owner_web_context
    svc = EndorsementService(db_session)
    objects = ObjectService(db_session)
    repo = objects.upsert_github_repository(
        repo_id=7,
        full_name="acme/multi",
        html_url="https://github.com/acme/multi",
    )
    human, _ = svc.upsert_human(
        ctx,
        object_id=UUID(repo.id),
        dimensions=["general"],
        expected_version=0,
        idempotency_key=uuid4(),
    )
    # native_star via internal upsert path
    native, _ = svc._upsert_row(  # noqa: SLF001
        owner_id=str(ctx.owner_id),
        actor_id=str(ctx.owner_id),
        writer_id=str(ctx.owner_id),
        object_id=repo.id,
        source_type="native_star",
        dimensions=[],
        reason=None,
        expected_version=0,
        allow_empty_dimensions=True,
    )
    assert human.id != native.id

    revoked, _ = svc.revoke(
        ctx,
        endorsement_id=UUID(human.id),
        expected_version=human.version,
        idempotency_key=uuid4(),
        require_approval=False,
    )
    assert revoked.status == "revoked"
    revoked_version = revoked.version
    restored = svc.restore(
        ctx,
        endorsement_id=UUID(human.id),
        expected_version=revoked_version,
        dimensions=["general"],
        reason="back",
    )
    assert restored.status == "active"
    assert restored.version == revoked_version + 1



def test_agent_approval_queue_flow(db_session, agent_context, owner_web_context) -> None:
    agent_ctx, _, _ = agent_context
    web_ctx, _ = owner_web_context
    svc = EndorsementService(db_session)
    writes = WriteRequestService(db_session)
    key = uuid4()

    with pytest.raises(ApprovalRequired) as pending:
        svc.request_agent_endorse(
            agent_ctx,
            url="https://example.org/agent",
            dimensions=["worth_studying"],
            reason="please",
            expected_version=0,
            idempotency_key=key,
        )
    request_id = pending.value.request_id
    assert request_id.endswith(str(key))

    # Changed params while pending
    with pytest.raises(Conflict):
        svc.request_agent_endorse(
            agent_ctx,
            url="https://example.org/agent",
            dimensions=["useful"],
            reason="changed",
            expected_version=0,
            idempotency_key=key,
        )

    writes.approve(
        owner_id=str(agent_ctx.owner_id),
        writer_id=str(agent_ctx.writer_id),
        operation="endorse",
        key=str(key),
    )
    row, replayed = svc.request_agent_endorse(
        agent_ctx,
        url="https://example.org/agent",
        dimensions=["worth_studying"],
        reason="please",
        expected_version=0,
        idempotency_key=key,
    )
    assert replayed is False
    assert row.source_type == "user_directed_agent"

    # Double consume / replay
    again, replayed = svc.request_agent_endorse(
        agent_ctx,
        url="https://example.org/agent",
        dimensions=["worth_studying"],
        reason="please",
        expected_version=0,
        idempotency_key=key,
    )
    assert replayed is True
    assert again.id == row.id
    _ = web_ctx


def test_reject_and_expire_prevent_write(db_session, agent_context) -> None:
    agent_ctx, _, _ = agent_context
    svc = EndorsementService(db_session)
    writes = WriteRequestService(db_session)
    key = uuid4()
    with pytest.raises(ApprovalRequired):
        svc.request_agent_endorse(
            agent_ctx,
            url="https://example.org/reject",
            expected_version=0,
            idempotency_key=key,
        )
    writes.reject(
        owner_id=str(agent_ctx.owner_id),
        writer_id=str(agent_ctx.writer_id),
        operation="endorse",
        key=str(key),
    )
    with pytest.raises(Conflict):
        svc.request_agent_endorse(agent_ctx, url="https://example.org/reject",
                                  expected_version=0, idempotency_key=key)
    key = uuid4()
    with pytest.raises(ApprovalRequired):
        svc.request_agent_endorse(
            agent_ctx,
            url="https://example.org/reject",
            expected_version=0,
            idempotency_key=key,
        )
    row = db_session.get(
        __import__("yescue.db.models", fromlist=["WriteRequest"]).WriteRequest,
        (str(agent_ctx.owner_id), str(agent_ctx.writer_id), "endorse", str(key)),
    )
    assert row is not None
    row.expires_at = utcnow() - timedelta(seconds=1)
    db_session.flush()
    assert writes.expire_pending() == 1


def test_export_delete_tombstone_and_clear(
    db_session, owner_web_context, session_factory, db_path
) -> None:
    ctx, raw = owner_web_context
    svc = EndorsementService(db_session)
    row, _ = svc.upsert_human(
        ctx,
        url="https://example.org/export",
        dimensions=["general"],
        reason="keep private",
        expected_version=0,
        idempotency_key=uuid4(),
    )
    key = uuid4()
    # Force a consumed write_request tied to this endorsement for tombstone coverage.
    WriteRequestService(db_session).mark_consumed(
        owner_id=str(ctx.owner_id),
        writer_id=str(ctx.writer_id),
        operation="endorse",
        key=str(key),
        result_id=row.id,
        result_version=row.version,
        payload_hash="abc",
    )
    snap = svc.export_owner(ctx)
    parsed = json.loads(snap.to_json())
    assert parsed["format"] == "yescue-export-v1"
    assert "credentials" not in parsed
    assert "write_requests" not in parsed
    assert parsed["endorsements"][0]["reason"] == "keep private"

    deleted_id = UUID(row.id)
    svc.delete_endorsement(ctx, deleted_id)
    db_session.commit()
    from yescue.domain_errors import NotFound

    with pytest.raises(NotFound):
        svc.get(ctx, deleted_id)

    # Old idempotency key must not resurrect writes.
    with pytest.raises(Conflict):
        svc.upsert_human(
            ctx,
            url="https://example.org/export",
            expected_version=0,
            idempotency_key=key,
        )

    svc.clear_owner_database(ctx, database_path=db_path, confirm=True)
    assert not db_path.exists()

