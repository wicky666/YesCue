"""P1-05 MCP tools: auth, REST parity, approve/replay."""

from __future__ import annotations

import json
import os
import sys
from datetime import timedelta
from pathlib import Path
from uuid import uuid4

import pytest
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from yescue.db.engine import create_session_factory, make_engine
from yescue.db.migrate import upgrade_head
from yescue.db.seeds import seed_dimensions
from yescue.endorsements import EndorsementService, WriteRequestService
from yescue.identity import IdentityService, Scope, bootstrap_owner
from yescue.mcp.runtime import McpRuntime, tool_get, tool_profile, tool_search
from yescue.objects import ObjectService

ROOT = Path(__file__).resolve().parents[1]


def _boot_db(path: Path) -> None:
    upgrade_head(database_path=path)
    engine = make_engine(path)
    session = create_session_factory(engine)()
    bootstrap_owner(session)
    seed_dimensions(session)
    session.commit()
    session.close()
    engine.dispose()


def _issue_mcp_secret(db_path: Path, *, request_write: bool = True) -> str:
    engine = make_engine(db_path)
    session = create_session_factory(engine)()
    identity = IdentityService(session)
    owner = identity.get_local_owner()
    agent = identity.create_agent_identity(owner_id=owner.id, subject="mcp-test")
    scopes = [Scope.READ.value]
    if request_write:
        scopes.append(Scope.REQUEST_WRITE.value)
    _, secret = identity.issue_credential(
        owner_id=owner.id,
        writer_id=agent.id,
        kind="mcp",
        scopes=scopes,
        ttl=timedelta(hours=1),
    )
    session.commit()
    session.close()
    engine.dispose()
    return secret


async def _call_tool(session: ClientSession, name: str, arguments: dict):
    result = await session.call_tool(name, arguments)
    return result


@pytest.mark.asyncio
async def test_unknown_token_rejected(tmp_path: Path) -> None:
    db = tmp_path / "mcp.sqlite3"
    _boot_db(db)
    env = os.environ.copy()
    env["YESCUE_DATABASE_PATH"] = str(db)
    env["YESCUE_MCP_TOKEN"] = "not-a-real-secret"
    env["PYTHONPATH"] = str(ROOT / "src")
    params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "yescue.mcp.server"],
        cwd=str(tmp_path),
        env=env,
    )
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            result = await _call_tool(
                session,
                "yescue_search",
                {"limit": 5},
            )
            assert result.is_error
            payload = json.loads(result.content[0].text)
            assert payload["error"]["code"] == "UNAUTHENTICATED"


@pytest.mark.asyncio
async def test_rest_mcp_read_parity_and_revoke_auth(tmp_path: Path) -> None:
    db = tmp_path / "parity.sqlite3"
    _boot_db(db)
    secret = _issue_mcp_secret(db, request_write=True)

    engine = make_engine(db)
    session = create_session_factory(engine)()
    identity = IdentityService(session)
    owner = identity.get_local_owner()
    _, web_raw = identity.issue_credential(
        owner_id=owner.id,
        writer_id=owner.id,
        kind="web",
        scopes=[Scope.READ.value, Scope.REQUEST_WRITE.value],
        ttl=timedelta(hours=1),
    )
    web_ctx = identity.authenticate(web_raw)
    objects = ObjectService(session)
    repo = objects.upsert_github_repository(
        repo_id=7,
        full_name="acme/parity",
        html_url="https://github.com/acme/parity",
        metadata={"topics": ["mcp"], "language": "Python"},
    )
    human, _ = EndorsementService(session).upsert_human(
        web_ctx,
        object_id=__import__("uuid").UUID(repo.id),
        dimensions=["worth_studying"],
        reason="parity",
        expected_version=0,
        idempotency_key=uuid4(),
    )
    session.commit()
    endorsement_id = human.id
    session.close()
    engine.dispose()

    runtime = McpRuntime(db)
    # Inject token for in-process calls
    os.environ["YESCUE_MCP_TOKEN"] = secret
    try:
        got = tool_get(runtime, endorsement_id)
        searched = tool_search(runtime, limit=10)
        profile = tool_profile(runtime)
    finally:
        os.environ.pop("YESCUE_MCP_TOKEN", None)

    assert got["endorsement_id"] == endorsement_id
    assert got["source_type"] == "human_direct"
    assert any(i["endorsement_id"] == endorsement_id for i in searched["items"])
    assert profile["algorithm_version"] == "profile-v1"
    assert profile["sample_count"] >= 1

    # STDIO path
    env = os.environ.copy()
    env["YESCUE_DATABASE_PATH"] = str(db)
    env["YESCUE_MCP_TOKEN"] = secret
    env["PYTHONPATH"] = str(ROOT / "src")
    params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "yescue.mcp.server"],
        cwd=str(tmp_path),
        env=env,
    )
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as client:
            await client.initialize()
            result = await _call_tool(
                client, "yescue_get", {"endorsement_id": endorsement_id}
            )
            assert not result.is_error
            # structured or text
            if result.structured_content:
                body = result.structured_content
            else:
                body = json.loads(result.content[0].text)
            assert body["endorsement_id"] == endorsement_id

            # Agent cannot revoke human_direct
            denied = await _call_tool(
                client,
                "yescue_revoke",
                {
                    "endorsement_id": endorsement_id,
                    "expected_version": 1,
                    "idempotency_key": str(uuid4()),
                },
            )
            assert denied.is_error
            err = json.loads(denied.content[0].text)
            assert err["error"]["code"] == "FORBIDDEN"


@pytest.mark.asyncio
async def test_endorse_approval_flow_and_replay(tmp_path: Path) -> None:
    db = tmp_path / "write.sqlite3"
    _boot_db(db)
    secret = _issue_mcp_secret(db, request_write=True)
    key = str(uuid4())

    env = os.environ.copy()
    env["YESCUE_DATABASE_PATH"] = str(db)
    env["YESCUE_MCP_TOKEN"] = secret
    env["PYTHONPATH"] = str(ROOT / "src")
    params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "yescue.mcp.server"],
        cwd=str(tmp_path),
        env=env,
    )

    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as client:
            await client.initialize()
            pending = await _call_tool(
                client,
                "yescue_endorse",
                {
                    "idempotency_key": key,
                    "expected_version": 0,
                    "url": "https://example.org/mcp-write",
                    "dimensions": ["worth_studying"],
                    "reason": "agent note",
                },
            )
            assert pending.is_error
            err = json.loads(pending.content[0].text)
            assert err["error"]["code"] == "APPROVAL_REQUIRED"
            request_id = err["error"]["approval_request_id"]

            # Approve via domain service (simulates Web)
            engine = make_engine(db)
            session = create_session_factory(engine)()
            identity = IdentityService(session)
            ctx = identity.authenticate(secret)
            writer, op, req_key = request_id.split(":")
            assert writer == str(ctx.writer_id)
            WriteRequestService(session).approve(
                owner_id=str(ctx.owner_id),
                writer_id=str(ctx.writer_id),
                operation=op,
                key=req_key,
            )
            session.commit()
            session.close()
            engine.dispose()

            ok = await _call_tool(
                client,
                "yescue_endorse",
                {
                    "idempotency_key": key,
                    "expected_version": 0,
                    "url": "https://example.org/mcp-write",
                    "dimensions": ["worth_studying"],
                    "reason": "agent note",
                },
            )
            assert not ok.is_error
            body = ok.structured_content or json.loads(ok.content[0].text)
            assert body["status"] == "active"
            assert body["replayed"] is False
            endorsement_id = body["endorsement_id"]

            replay = await _call_tool(
                client,
                "yescue_endorse",
                {
                    "idempotency_key": key,
                    "expected_version": 0,
                    "url": "https://example.org/mcp-write",
                    "dimensions": ["worth_studying"],
                    "reason": "agent note",
                },
            )
            assert not replay.is_error
            replay_body = replay.structured_content or json.loads(replay.content[0].text)
            assert replay_body["replayed"] is True
            assert replay_body["endorsement_id"] == endorsement_id

            # Changed params with same key after consume -> conflict
            conflict = await _call_tool(
                client,
                "yescue_endorse",
                {
                    "idempotency_key": key,
                    "expected_version": 0,
                    "url": "https://example.org/other",
                    "dimensions": ["useful"],
                },
            )
            assert conflict.is_error
            assert json.loads(conflict.content[0].text)["error"]["code"] == "CONFLICT"
