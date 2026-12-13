"""P1-02.01 / P1-02.02 migration and seed acceptance."""

from __future__ import annotations

from pathlib import Path

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError

from unilike.db.engine import create_session_factory, make_engine
from unilike.db.migrate import downgrade_base, upgrade_head
from unilike.db.models import Identity, ObjectAlias, ObjectRow
from unilike.db.seeds import seed_dimensions
from unilike.identity import bootstrap_owner
from unilike.timeutil import utcnow


def test_upgrade_downgrade_reupgrade(tmp_path: Path) -> None:
    path = tmp_path / "cycle.sqlite3"
    upgrade_head(database_path=path)
    eng = create_engine(f"sqlite+pysqlite:///{path.as_posix()}")
    with eng.connect() as conn:
        version = conn.execute(text("select version_num from alembic_version")).scalar_one()
        dims = conn.execute(text("select count(*) from dimensions")).scalar_one()
    eng.dispose()
    assert version == "20261213_0003"
    assert dims == 6

    downgrade_base(database_path=path)
    eng = create_engine(f"sqlite+pysqlite:///{path.as_posix()}")
    with eng.connect() as conn:
        tables = {
            r[0]
            for r in conn.execute(
                text("SELECT name FROM sqlite_master WHERE type='table'")
            )
        }
    eng.dispose()
    assert "identities" not in tables

    upgrade_head(database_path=path)
    eng = create_engine(f"sqlite+pysqlite:///{path.as_posix()}")
    with eng.connect() as conn:
        dims = conn.execute(text("select count(*) from dimensions")).scalar_one()
    eng.dispose()
    assert dims == 6


def test_seed_dimensions_idempotent(db_session) -> None:
    first = seed_dimensions(db_session)
    second = seed_dimensions(db_session)
    assert first == 0  # already seeded by fixture
    assert second == 0


def test_reject_conflicting_current_alias(db_session) -> None:
    now = utcnow()
    a = ObjectRow(
        id="00000000-0000-4000-8000-0000000000a1",
        canonical_key="github:repository:1",
        type="repository",
        source="github",
        external_id="1",
        url="https://github.com/a/b",
        title="a/b",
        object_metadata={},
        created_at=now,
    )
    b = ObjectRow(
        id="00000000-0000-4000-8000-0000000000a2",
        canonical_key="github:repository:2",
        type="repository",
        source="github",
        external_id="2",
        url="https://github.com/c/d",
        title="c/d",
        object_metadata={},
        created_at=now,
    )
    db_session.add_all([a, b])
    db_session.flush()
    db_session.add(
        ObjectAlias(
            id="00000000-0000-4000-8000-0000000000b1",
            object_id=a.id,
            alias_key="github:full_name:acme/app",
            source="github",
            valid_from=now,
            valid_until=None,
        )
    )
    db_session.flush()
    db_session.add(
        ObjectAlias(
            id="00000000-0000-4000-8000-0000000000b2",
            object_id=b.id,
            alias_key="github:full_name:acme/app",
            source="github",
            valid_from=now,
            valid_until=None,
        )
    )
    with pytest.raises(IntegrityError):
        db_session.flush()
    db_session.rollback()


def test_reject_cross_owner_credential_writer(db_session) -> None:
    owner = bootstrap_owner(db_session)
    other_id = "00000000-0000-4000-8000-0000000000c1"
    db_session.add(
        Identity(
            id=other_id,
            owner_id=other_id,
            type="local",
            provider="local",
            provider_subject=other_id,
            created_at=utcnow(),
        )
    )
    db_session.flush()
    from unilike.db.models import Credential

    db_session.add(
        Credential(
            id="00000000-0000-4000-8000-0000000000c2",
            owner_id=owner.id,
            writer_id=other_id,
            kind="web",
            secret_hash="x" * 64,
            scopes=["read"],
            expires_at=utcnow(),
        )
    )
    with pytest.raises(IntegrityError):
        db_session.flush()
    db_session.rollback()

