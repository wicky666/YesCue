"""V09.1 evidence: isolated GitHub two-round import, STDIO MCP write cycle, loopback ports.

Never prints tokens, repo names, or endorsement text. Writes counts-only JSON.
"""
from __future__ import annotations

import asyncio
import json
import os
import socket
import sys
from datetime import timedelta
from pathlib import Path
from uuid import uuid4

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from sqlalchemy import func, select

from yescue.db.engine import create_session_factory, make_engine
from yescue.db.migrate import upgrade_head
from yescue.db.models import Credential, Endorsement
from yescue.db.seeds import seed_dimensions
from yescue.endorsements import WriteRequestService
from yescue.github.client import GitHubClient
from yescue.github.import_service import StarImportService
from yescue.identity import IdentityService, Scope, bootstrap_owner

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
OUT = ROOT / "docs" / "delivery" / "reports" / "v09-latest.json"


def _failed(result) -> bool:
    return bool(getattr(result, "is_error", False) or getattr(result, "isError", False))


def _body(result):
    structured = getattr(result, "structured_content", None) or getattr(result, "structuredContent", None)
    if structured:
        return structured
    if result.content:
        return json.loads(result.content[0].text)
    return {}


def _error_code(result) -> str | None:
    if not _failed(result):
        return None
    try:
        return _body(result)["error"]["code"]
    except Exception:
        return "PARSE_ERROR"


def _stdio(db: Path, secret: str) -> StdioServerParameters:
    env = os.environ.copy()
    env["YESCUE_DATABASE_PATH"] = str(db)
    env["YESCUE_MCP_TOKEN"] = secret
    env["PYTHONPATH"] = str(ROOT / "src")
    env.pop("YESCUE_GITHUB_TOKEN", None)
    return StdioServerParameters(
        command=sys.executable,
        args=["-m", "yescue.mcp.server"],
        cwd=str(ROOT),
        env=env,
    )


def _approve(db: Path, secret: str, request_id: str, *, reject: bool = False) -> None:
    engine = make_engine(db)
    session = create_session_factory(engine)()
    try:
        identity = IdentityService(session)
        ctx = identity.authenticate(secret)
        writer, operation, key = request_id.split(":")
        writes = WriteRequestService(session)
        args = dict(owner_id=str(ctx.owner_id), writer_id=writer, operation=operation, key=key)
        if reject:
            writes.reject(**args)
        else:
            writes.approve(**args)
        session.commit()
    finally:
        session.close()
        engine.dispose()


async def mcp_cycle(db: Path, read_secret: str, write_secret: str) -> dict:
    report: dict = {}
    async with stdio_client(_stdio(db, read_secret)) as (read, write):
        async with ClientSession(read, write) as client:
            await client.initialize()
            tools = {t.name for t in (await client.list_tools()).tools}
            searched = await client.call_tool("yescue_search", {"limit": 1, "status": "active"})
            blocked = await client.call_tool(
                "yescue_endorse",
                {
                    "url": "https://example.org/v09-readonly",
                    "expected_version": 0,
                    "idempotency_key": str(uuid4()),
                    "dimensions": ["worth_studying"],
                },
            )
            report["readonly"] = {
                "tool_count": len(tools),
                "search_error": _error_code(searched),
                "write_error": _error_code(blocked),
            }

    approve_key = str(uuid4())
    deny_key = str(uuid4())
    async with stdio_client(_stdio(db, write_secret)) as (read, write):
        async with ClientSession(read, write) as client:
            await client.initialize()
            pending = await client.call_tool(
                "yescue_endorse",
                {
                    "url": "https://example.org/v09-write",
                    "expected_version": 0,
                    "idempotency_key": approve_key,
                    "dimensions": ["worth_studying"],
                },
            )
            deny_pending = await client.call_tool(
                "yescue_endorse",
                {
                    "url": "https://example.org/v09-deny",
                    "expected_version": 0,
                    "idempotency_key": deny_key,
                    "dimensions": ["worth_studying"],
                },
            )
            report["pending"] = {
                "approve_code": _error_code(pending),
                "deny_code": _error_code(deny_pending),
            }
            approve_id = _body(pending).get("error", {}).get("approval_request_id")
            deny_id = _body(deny_pending).get("error", {}).get("approval_request_id")
            if approve_id:
                _approve(db, write_secret, approve_id)
            if deny_id:
                _approve(db, write_secret, deny_id, reject=True)

            created = await client.call_tool(
                "yescue_endorse",
                {
                    "url": "https://example.org/v09-write",
                    "expected_version": 0,
                    "idempotency_key": approve_key,
                    "dimensions": ["worth_studying"],
                },
            )
            replay = await client.call_tool(
                "yescue_endorse",
                {
                    "url": "https://example.org/v09-write",
                    "expected_version": 0,
                    "idempotency_key": approve_key,
                    "dimensions": ["worth_studying"],
                },
            )
            after_deny = await client.call_tool(
                "yescue_endorse",
                {
                    "url": "https://example.org/v09-deny",
                    "expected_version": 0,
                    "idempotency_key": deny_key,
                    "dimensions": ["worth_studying"],
                },
            )
            created_body = _body(created) if not _failed(created) else {}
            replay_body = _body(replay) if not _failed(replay) else {}
            report["write"] = {
                "approve_error": _error_code(created),
                "replayed": bool(replay_body.get("replayed")),
                "same_id": created_body.get("endorsement_id") == replay_body.get("endorsement_id"),
                "after_deny": _error_code(after_deny),
            }

            endorsement_id = created_body.get("endorsement_id")
            version = created_body.get("result_version") or 1
            if endorsement_id:
                rev_key = str(uuid4())
                rev_pending = await client.call_tool(
                    "yescue_revoke",
                    {
                        "endorsement_id": endorsement_id,
                        "expected_version": version,
                        "idempotency_key": rev_key,
                    },
                )
                rev_id = _body(rev_pending).get("error", {}).get("approval_request_id")
                if rev_id:
                    _approve(db, write_secret, rev_id)
                revoked = await client.call_tool(
                    "yescue_revoke",
                    {
                        "endorsement_id": endorsement_id,
                        "expected_version": version,
                        "idempotency_key": rev_key,
                    },
                )
                report["agent_revoke"] = {
                    "pending": _error_code(rev_pending),
                    "done_error": _error_code(revoked),
                    "status": None if _failed(revoked) else _body(revoked).get("status"),
                }

    engine = make_engine(db)
    session = create_session_factory(engine)()
    try:
        identity = IdentityService(session)
        ctx = identity.authenticate(write_secret)
        row = session.scalar(
            select(Credential).where(
                Credential.writer_id == str(ctx.writer_id),
                Credential.revoked_at.is_(None),
            )
        )
        if row:
            identity.revoke_credential(row.id, owner_id=str(ctx.owner_id))
            session.commit()
    finally:
        session.close()
        engine.dispose()

    async with stdio_client(_stdio(db, write_secret)) as (read, write):
        async with ClientSession(read, write) as client:
            await client.initialize()
            dead = await client.call_tool("yescue_search", {"limit": 1, "status": "active"})
            report["after_revoke"] = _error_code(dead)
    return report


def github_two_round(db: Path, token: str) -> dict:
    upgrade_head(database_path=db)
    engine = make_engine(db)
    session = create_session_factory(engine)()
    bootstrap_owner(session)
    seed_dimensions(session)
    owner = IdentityService(session).get_local_owner()
    client = GitHubClient(token)
    try:
        preview = client.preview_account()
        svc = StarImportService(session, client)
        first = svc.start(owner_id=owner.id)
        session.commit()
        first = svc.run(first.id, owner_id=owner.id)
        session.commit()
        p1 = svc.get_progress(first.id, owner_id=owner.id)
        second = svc.start(owner_id=owner.id)
        session.commit()
        second = svc.run(second.id, owner_id=owner.id)
        session.commit()
        p2 = svc.get_progress(second.id, owner_id=owner.id)
        native = session.scalar(
            select(func.count()).select_from(Endorsement).where(
                Endorsement.owner_id == owner.id,
                Endorsement.source_type == "native_star",
                Endorsement.status == "active",
            )
        )
        return {
            "status": "passed" if first.status == "succeeded" and second.status == "succeeded" else "failed",
            "login_present": bool(preview.login),
            "first_status": first.status,
            "first_counts": dict(p1.counts or {}),
            "second_status": second.status,
            "second_counts": dict(p2.counts or {}),
            "active_native_star": int(native or 0),
            "second_created": int((p2.counts or {}).get("created") or 0),
        }
    finally:
        client.close()
        session.close()
        engine.dispose()


def ports() -> dict:
    from scripts.start_local import HOST, require_ports

    require_ports()
    occupied = False
    probe = socket.socket()
    try:
        if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            probe.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        probe.bind((HOST, 8765))
        try:
            require_ports()
        except SystemExit as exc:
            occupied = "8765" in str(exc)
    finally:
        probe.close()
    return {"loopback_host": HOST, "conflict_detected": occupied}


def boot(db: Path) -> None:
    upgrade_head(database_path=db)
    engine = make_engine(db)
    session = create_session_factory(engine)()
    bootstrap_owner(session)
    seed_dimensions(session)
    session.commit()
    session.close()
    engine.dispose()


def issue_secrets(db: Path) -> tuple[str, str]:
    engine = make_engine(db)
    session = create_session_factory(engine)()
    identity = IdentityService(session)
    owner = identity.get_local_owner()
    reader = identity.create_agent_identity(owner_id=owner.id, subject="v09-read")
    writer = identity.create_agent_identity(owner_id=owner.id, subject="v09-write")
    _, read_secret = identity.issue_credential(
        owner_id=owner.id, writer_id=reader.id, kind="mcp",
        scopes=[Scope.READ.value], ttl=timedelta(hours=1),
    )
    _, write_secret = identity.issue_credential(
        owner_id=owner.id, writer_id=writer.id, kind="mcp",
        scopes=[Scope.READ.value, Scope.REQUEST_WRITE.value], ttl=timedelta(hours=1),
    )
    session.commit()
    session.close()
    engine.dispose()
    return read_secret, write_secret


def main() -> int:
    report: dict = {"package": "V09.1", "ok": True, "scenarios": {}}
    work = ROOT / ".local" / "v09-acceptance"
    work.mkdir(parents=True, exist_ok=True)
    db = work / "v09.sqlite3"
    if db.exists():
        db.unlink()
    for suffix in ("-wal", "-shm"):
        extra = Path(str(db) + suffix)
        if extra.exists():
            extra.unlink()

    try:
        report["scenarios"]["A11_ports"] = {"status": "passed", **ports()}
    except Exception as exc:
        report["scenarios"]["A11_ports"] = {"status": "failed", "error": type(exc).__name__}
        report["ok"] = False

    token = os.environ.get("YESCUE_GITHUB_TOKEN", "").strip()
    if not token:
        report["scenarios"]["A11_github"] = {"status": "blocked", "reason": "YESCUE_GITHUB_TOKEN missing"}
        report["ok"] = False
        boot(db)
    else:
        try:
            github = github_two_round(db, token)
            report["scenarios"]["A11_github"] = github
            if github.get("status") != "passed":
                report["ok"] = False
        except Exception as exc:
            report["scenarios"]["A11_github"] = {"status": "failed", "error": type(exc).__name__}
            report["ok"] = False
            if not db.exists():
                boot(db)

    try:
        read_secret, write_secret = issue_secrets(db)
        mcp = asyncio.run(mcp_cycle(db, read_secret, write_secret))
        readonly_ok = (
            mcp.get("readonly", {}).get("write_error") == "FORBIDDEN"
            and mcp.get("readonly", {}).get("search_error") is None
        )
        write_ok = (
            mcp.get("pending", {}).get("approve_code") == "APPROVAL_REQUIRED"
            and mcp.get("write", {}).get("replayed") is True
        )
        deny_ok = mcp.get("write", {}).get("after_deny") == "CONFLICT"
        revoke_ok = mcp.get("after_revoke") == "UNAUTHENTICATED"
        report["scenarios"]["A08_mcp"] = {
            "status": "passed" if readonly_ok and write_ok and deny_ok and revoke_ok else "failed",
            "transport": "official-sdk-stdio",
            "desktop_client": "untested",
            **mcp,
        }
        if report["scenarios"]["A08_mcp"]["status"] != "passed":
            report["ok"] = False
    except Exception as exc:
        report["scenarios"]["A08_mcp"] = {"status": "failed", "error": type(exc).__name__, "detail": str(exc)[:200]}
        report["ok"] = False

    OUT.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print("V09_EVIDENCE", "OK" if report["ok"] else "BLOCKED_OR_FAILED")
    print("wrote", OUT.relative_to(ROOT).as_posix())
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
