"""Shared pytest fixtures. Personal data directories are never used."""

from __future__ import annotations

import json
from collections.abc import Iterator
from datetime import timedelta
from pathlib import Path
from uuid import UUID

import pytest
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from unilike.db.engine import create_session_factory, make_engine
from unilike.db.migrate import upgrade_head
from unilike.db.seeds import seed_dimensions
from unilike.identity import IdentityService, Scope, bootstrap_owner
from unilike.identity.context import AccessContext

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = Path(__file__).resolve().parent / "fixtures" / "mcp"


@pytest.fixture
def project_root() -> Path:
    return ROOT


@pytest.fixture
def temp_database_path(tmp_path: Path) -> Path:
    path = tmp_path / "probe.sqlite3"
    path.touch()
    return path


@pytest.fixture
def load_json():
    def _load(relative: str) -> dict:
        with (FIXTURES / relative).open(encoding="utf-8") as handle:
            return json.load(handle)

    return _load


@pytest.fixture
def db_path(tmp_path: Path) -> Path:
    path = tmp_path / "unilike-test.sqlite3"
    upgrade_head(database_path=path)
    return path


@pytest.fixture
def db_engine(db_path: Path) -> Iterator[Engine]:
    engine = make_engine(db_path)
    try:
        yield engine
    finally:
        engine.dispose()


@pytest.fixture
def session_factory(db_engine: Engine) -> sessionmaker[Session]:
    return create_session_factory(db_engine)


@pytest.fixture
def db_session(session_factory: sessionmaker[Session]) -> Iterator[Session]:
    session = session_factory()
    try:
        bootstrap_owner(session)
        seed_dimensions(session)
        session.commit()
        yield session
        if session.is_active:
            session.commit()
    except Exception:
        if session.is_active:
            session.rollback()
        raise
    finally:
        session.close()


@pytest.fixture
def owner_web_context(db_session: Session) -> tuple[AccessContext, str]:
    service = IdentityService(db_session)
    owner = service.get_local_owner()
    _, raw = service.issue_credential(
        owner_id=owner.id,
        writer_id=owner.id,
        kind="web",
        scopes=[Scope.READ.value, Scope.REQUEST_WRITE.value],
        ttl=timedelta(hours=1),
    )
    db_session.commit()
    return service.authenticate(raw), raw


@pytest.fixture
def agent_context(db_session: Session) -> tuple[AccessContext, str, UUID]:
    service = IdentityService(db_session)
    owner = service.get_local_owner()
    agent = service.create_agent_identity(owner_id=owner.id, subject="codex-test")
    _, raw = service.issue_credential(
        owner_id=owner.id,
        writer_id=agent.id,
        kind="mcp",
        scopes=[Scope.READ.value, Scope.REQUEST_WRITE.value],
        ttl=timedelta(hours=1),
    )
    db_session.commit()
    ctx = service.authenticate(raw)
    return ctx, raw, UUID(agent.id)
