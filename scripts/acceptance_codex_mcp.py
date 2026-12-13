"""Provision a temp DB + MCP token for a live Codex CLI MCP probe."""

from __future__ import annotations

import json
import os
from datetime import timedelta
from pathlib import Path
from uuid import uuid4

from unilike.db.engine import create_session_factory, make_engine
from unilike.db.migrate import upgrade_head
from unilike.db.seeds import seed_dimensions
from unilike.endorsements import EndorsementService
from unilike.identity import IdentityService, Scope, bootstrap_owner
from unilike.identity.context import AccessContext

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / ".local" / "g1-codex"
OUT_DIR.mkdir(parents=True, exist_ok=True)
DB = OUT_DIR / "mcp.sqlite3"
META = OUT_DIR / "mcp-meta.json"


def main() -> None:
    if DB.exists():
        DB.unlink()
    for suffix in ("-wal", "-shm"):
        p = Path(str(DB) + suffix)
        if p.exists():
            p.unlink()
    upgrade_head(database_path=DB)
    engine = make_engine(DB)
    session = create_session_factory(engine)()
    bootstrap_owner(session)
    seed_dimensions(session)
    identity = IdentityService(session)
    owner = identity.get_local_owner()
    web_ctx = AccessContext(
        owner_id=__import__("uuid").UUID(owner.id),
        actor_id=__import__("uuid").UUID(owner.id),
        writer_id=__import__("uuid").UUID(owner.id),
        scopes=frozenset({Scope.READ.value, Scope.REQUEST_WRITE.value}),
        kind="web",
    )
    EndorsementService(session).upsert_human(
        web_ctx,
        url="https://example.org/codex-probe",
        dimensions=["worth_studying"],
        reason="codex-a5-probe",
        expected_version=0,
        idempotency_key=uuid4(),
    )
    agent = identity.create_agent_identity(owner_id=owner.id, subject="codex-g1")
    _, secret = identity.issue_credential(
        owner_id=owner.id,
        writer_id=agent.id,
        kind="mcp",
        scopes=[Scope.READ.value, Scope.REQUEST_WRITE.value],
        ttl=timedelta(hours=2),
    )
    session.commit()
    session.close()
    engine.dispose()
    META.write_text(
        json.dumps(
            {
                "database_path": str(DB),
                "mcp_token": secret,
                "uv": str(ROOT / ".venv" / "Scripts" / "uv.exe")
                if (ROOT / ".venv" / "Scripts" / "uv.exe").exists()
                else "uv",
                "cwd": str(ROOT),
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    print(str(META))


if __name__ == "__main__":
    main()
