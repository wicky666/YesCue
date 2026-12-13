"""Application runtime state shared across requests."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from unilike.api.security import SecurityService
from unilike.db.models import AppMeta
from unilike.identity.service import get_hmac_key


REVISION_KEY = "data_revision"


@dataclass
class AppState:
    engine: Engine
    session_factory: sessionmaker[Session]
    security: SecurityService
    database_path: Path
    web_origin: str = "http://127.0.0.1:3000"

    def get_revision(self, session: Session) -> int:
        row = session.get(AppMeta, REVISION_KEY)
        if row is None:
            session.add(AppMeta(key=REVISION_KEY, value="0"))
            session.flush()
            return 0
        return int(row.value)

    def bump_revision(self, session: Session) -> int:
        current = self.get_revision(session)
        nxt = current + 1
        row = session.get(AppMeta, REVISION_KEY)
        if row is None:
            session.add(AppMeta(key=REVISION_KEY, value=str(nxt)))
        else:
            row.value = str(nxt)
        session.flush()
        return nxt


def build_security(session: Session) -> SecurityService:
    secret = get_hmac_key(session)
    return SecurityService(secret=secret)
