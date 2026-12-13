"""P1-02.03 identity and access policy."""

from __future__ import annotations

from datetime import timedelta
from uuid import UUID, uuid4

import pytest

from unilike.domain_errors import Forbidden
from unilike.endorsements import EndorsementService
from unilike.identity import IdentityService, Scope
from unilike.identity.context import AccessContext


def test_owner_isolation_get_search_export(db_session, owner_web_context) -> None:
    ctx_a, _ = owner_web_context
    endorsements = EndorsementService(db_session)

    row, _ = endorsements.upsert_human(
        ctx_a,
        url="https://example.org/a",
        dimensions=["general"],
        reason=None,
        expected_version=0,
        idempotency_key=uuid4(),
    )
    db_session.commit()

    forged = AccessContext(
        owner_id=UUID(int=1),
        actor_id=UUID(int=1),
        writer_id=UUID(int=1),
        scopes=frozenset({Scope.READ.value, Scope.REQUEST_WRITE.value}),
        kind="web",
    )
    with pytest.raises(Forbidden):
        endorsements.get(forged, UUID(row.id))
    assert endorsements.search(forged) == []
    assert endorsements.get(ctx_a, UUID(row.id)).id == row.id
    snap = endorsements.export_owner(ctx_a)
    assert snap.owner_id == str(ctx_a.owner_id)
    assert "credentials" not in snap.payload
    assert len(snap.payload["endorsements"]) == 1


def test_agent_cannot_modify_human_record(
    db_session, owner_web_context, agent_context
) -> None:
    web_ctx, _ = owner_web_context
    agent_ctx, _, _ = agent_context
    endorsements = EndorsementService(db_session)

    row, _ = endorsements.upsert_human(
        web_ctx,
        url="https://example.org/policy",
        expected_version=0,
        idempotency_key=uuid4(),
    )
    db_session.commit()
    with pytest.raises(Forbidden):
        endorsements.revoke(
            agent_ctx,
            endorsement_id=UUID(row.id),
            expected_version=row.version,
            idempotency_key=uuid4(),
        )


def test_cross_owner_identity_reference_denied(db_session, owner_web_context) -> None:
    ctx, _ = owner_web_context
    service = IdentityService(db_session)
    with pytest.raises(Forbidden):
        service.assert_same_owner_identity(str(ctx.owner_id), str(UUID(int=99)))
