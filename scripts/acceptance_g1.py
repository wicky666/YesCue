"""G1 acceptance driver: real GitHub import + A2–A6 API/MCP on a temp DB.

Does not print tokens or personal repo names beyond counts/login length.
Requires UNILIKE_GITHUB_TOKEN in the environment for A1.
"""

from __future__ import annotations

import json
import os
import sys
from datetime import timedelta
from pathlib import Path
from uuid import uuid4

from fastapi.testclient import TestClient

from unilike.api.app import create_app
from unilike.db.engine import create_session_factory, make_engine
from unilike.db.migrate import upgrade_head
from unilike.db.seeds import seed_dimensions
from unilike.domain_errors import ApprovalRequired
from unilike.endorsements import EndorsementService, WriteRequestService
from unilike.github.client import GitHubClient
from unilike.github.import_service import StarImportService
from unilike.identity import IdentityService, Scope, bootstrap_owner
from unilike.mcp.runtime import McpRuntime, tool_endorse, tool_get, tool_profile, tool_revoke, tool_search

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "delivery" / "reports" / "g1-acceptance-latest.json"


def pair(client: TestClient, app) -> dict:
    r = client.post(
        "/v1/session",
        json={"code": app.state.pairing_code},
        headers={"Host": "127.0.0.1:8765", "Origin": "http://127.0.0.1:3000"},
    )
    assert r.status_code == 200, r.text
    return r.json()


def main() -> int:
    report: dict = {"scenarios": {}, "ok": True}
    token = os.environ.get("UNILIKE_GITHUB_TOKEN", "").strip()
    work = ROOT / ".local" / "g1-acceptance"
    work.mkdir(parents=True, exist_ok=True)
    db = work / "g1.sqlite3"
    if db.exists():
        db.unlink()
    for suffix in ("-wal", "-shm"):
        p = Path(str(db) + suffix)
        if p.exists():
            p.unlink()

    # --- A1 real import ---
    if not token:
        report["scenarios"]["A1"] = {"status": "blocked", "reason": "UNILIKE_GITHUB_TOKEN missing"}
        report["ok"] = False
    else:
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
            run = svc.start(owner_id=owner.id)
            session.commit()
            finished = svc.run(run.id, owner_id=owner.id)
            session.commit()
            progress = svc.get_progress(finished.id, owner_id=owner.id)
            # second import
            run2 = svc.start(owner_id=owner.id)
            session.commit()
            finished2 = svc.run(run2.id, owner_id=owner.id)
            session.commit()
            progress2 = svc.get_progress(finished2.id, owner_id=owner.id)
            from sqlalchemy import func, select
            from unilike.db.models import Endorsement

            native = session.scalar(
                select(func.count()).select_from(Endorsement).where(
                    Endorsement.owner_id == owner.id,
                    Endorsement.source_type == "native_star",
                    Endorsement.status == "active",
                )
            )
            report["scenarios"]["A1"] = {
                "status": "passed" if finished.status == "succeeded" and (native or 0) >= 1 else "failed",
                "login_present": bool(preview.login),
                "first_status": finished.status,
                "first_counts": dict(progress.counts or {}),
                "second_status": finished2.status,
                "second_counts": dict(progress2.counts or {}),
                "active_native_star": int(native or 0),
            }
            if report["scenarios"]["A1"]["status"] != "passed":
                report["ok"] = False
        except Exception as exc:  # noqa: BLE001
            report["scenarios"]["A1"] = {"status": "failed", "error": type(exc).__name__}
            report["ok"] = False
        finally:
            client.close()
            session.close()
            engine.dispose()

    os.environ["UNILIKE_DATABASE_PATH"] = str(db)
    app = create_app(database_path=db)
    api = TestClient(app, base_url="http://127.0.0.1:8765")
    tokens = pair(api, app)
    headers = {
        "Host": "127.0.0.1:8765",
        "Origin": "http://127.0.0.1:3000",
        "X-CSRF-Token": tokens["csrf_token"],
    }

    # --- A2 human endorse ---
    key = str(uuid4())
    url = "https://Example.COM:443/Path/Test?x=1#frag"
    r1 = api.post(
        "/v1/endorsements",
        json={
            "idempotency_key": key,
            "expected_version": 0,
            "url": url,
            "dimensions": ["worth_studying"],
            "reason": "g1-a2 acceptance",
        },
        headers=headers,
    )
    r2 = api.post(
        "/v1/endorsements",
        json={
            "idempotency_key": key,
            "expected_version": 0,
            "url": url,
            "dimensions": ["worth_studying"],
            "reason": "g1-a2 acceptance",
        },
        headers=headers,
    )
    a2_ok = r1.status_code == 200 and r2.status_code == 200 and r2.json().get("replayed") is True
    human_id = r1.json().get("endorsement_id") if r1.status_code == 200 else None
    report["scenarios"]["A2"] = {
        "status": "passed" if a2_ok else "failed",
        "create": r1.status_code,
        "replay": r2.status_code,
        "replayed": r2.json().get("replayed") if r2.status_code == 200 else None,
    }
    if not a2_ok:
        report["ok"] = False

    # --- A3 search / cursor / isolation ---
    search = api.get("/v1/endorsements?source_type=human_direct&limit=5", headers={"Host": "127.0.0.1:8765"})
    bad = api.get("/v1/endorsements?cursor=not-a-cursor", headers={"Host": "127.0.0.1:8765"})
    missing = api.get(f"/v1/endorsements/{uuid4()}", headers={"Host": "127.0.0.1:8765"})
    a3_ok = search.status_code == 200 and bad.status_code == 400 and missing.status_code == 404
    report["scenarios"]["A3"] = {
        "status": "passed" if a3_ok else "failed",
        "search": search.status_code,
        "bad_cursor": bad.status_code,
        "missing": missing.status_code,
        "items": len(search.json().get("items", [])) if search.status_code == 200 else 0,
    }
    if not a3_ok:
        report["ok"] = False

    # --- A4 profile ---
    profile = api.get("/v1/profile", headers={"Host": "127.0.0.1:8765"})
    a4_ok = profile.status_code == 200 and profile.json().get("algorithm_version") == "profile-v1"
    report["scenarios"]["A4"] = {
        "status": "passed" if a4_ok else "failed",
        "sample_count": profile.json().get("sample_count") if profile.status_code == 200 else None,
    }
    if not a4_ok:
        report["ok"] = False

    # --- A5 MCP tools via runtime (Codex CLI path recorded separately) ---
    engine = make_engine(db)
    session = create_session_factory(engine)()
    identity = IdentityService(session)
    owner = identity.get_local_owner()
    agent = identity.create_agent_identity(owner_id=owner.id, subject="g1-mcp")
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

    os.environ["UNILIKE_MCP_TOKEN"] = secret
    rt = McpRuntime(db)
    searched = tool_search(rt, q="g1-a2", limit=10)
    got = tool_get(rt, human_id) if human_id else None
    prof = tool_profile(rt)
    endorse_key = str(uuid4())
    pending_ok = False
    approval_id = None
    try:
        tool_endorse(
            rt,
            idempotency_key=endorse_key,
            expected_version=0,
            url="https://example.org/g1-agent",
            dimensions=["worth_studying"],
            reason="agent-g1",
        )
    except ApprovalRequired as exc:
        pending_ok = True
        approval_id = exc.request_id

    # reject path with a second key
    reject_key = str(uuid4())
    reject_id = None
    try:
        tool_endorse(
            rt,
            idempotency_key=reject_key,
            expected_version=0,
            url="https://example.org/g1-reject",
            dimensions=["useful"],
        )
    except ApprovalRequired as exc:
        reject_id = exc.request_id

    engine = make_engine(db)
    session = create_session_factory(engine)()
    ctx = IdentityService(session).authenticate(secret)
    writes = WriteRequestService(session)
    if reject_id and ":" in reject_id:
        op, key = reject_id.split(":", 1)
        writes.reject(owner_id=str(ctx.owner_id), writer_id=str(ctx.writer_id), operation=op, key=key)
    if approval_id and ":" in approval_id:
        op, key = approval_id.split(":", 1)
        writes.approve(owner_id=str(ctx.owner_id), writer_id=str(ctx.writer_id), operation=op, key=key)
    session.commit()
    session.close()
    engine.dispose()

    agent_row = None
    if pending_ok and approval_id:
        agent_row = tool_endorse(
            rt,
            idempotency_key=endorse_key,
            expected_version=0,
            url="https://example.org/g1-agent",
            dimensions=["worth_studying"],
            reason="agent-g1",
        )

    # restart: new runtime, same DB
    rt2 = McpRuntime(db)
    after = tool_get(rt2, agent_row["endorsement_id"]) if agent_row else None
    a5_ok = (
        pending_ok
        and agent_row is not None
        and after is not None
        and after["endorsement_id"] == agent_row["endorsement_id"]
        and got is not None
        and got.get("reason") == "g1-a2 acceptance"
        and prof.get("algorithm_version") == "profile-v1"
        and any(i.get("endorsement_id") == human_id for i in searched.get("items", []))
    )
    report["scenarios"]["A5"] = {
        "status": "passed" if a5_ok else "failed",
        "client": "official-python-mcp-runtime",
        "approval_required": pending_ok,
        "agent_status": agent_row.get("status") if agent_row else None,
        "restart_same_id": bool(after and agent_row and after["endorsement_id"] == agent_row["endorsement_id"]),
        "codex_cli": "see companion probe",
    }
    if not a5_ok:
        report["ok"] = False

    # --- A6 export / delete / clear on disposable DB ---
    exported = api.post("/v1/me/export", headers=headers)
    export_ok = exported.status_code == 200 and "credentials" not in exported.json()
    if human_id:
        detail = api.get(f"/v1/endorsements/{human_id}", headers={"Host": "127.0.0.1:8765"})
        version = detail.json()["version"]
        revoked = api.post(
            f"/v1/endorsements/{human_id}/revoke",
            json={"idempotency_key": str(uuid4()), "expected_version": version},
            headers=headers,
        )
    else:
        revoked = None
    # Release MCP engines before unlink (Windows file lock).
    for runtime in (rt, rt2):
        try:
            runtime.engine.dispose()
        except Exception:  # noqa: BLE001
            pass
    cleared = api.delete(
        "/v1/me",
        headers={**headers, "X-Confirm-Code": app.state.confirm_code},
    )
    a6_ok = export_ok and cleared.status_code == 204 and (revoked is None or revoked.status_code == 200)
    report["scenarios"]["A6"] = {
        "status": "passed" if a6_ok else "failed",
        "export": exported.status_code,
        "revoke": None if revoked is None else revoked.status_code,
        "clear": cleared.status_code,
    }
    if not a6_ok:
        report["ok"] = False

    OUT.write_text(json.dumps(report, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")
    print(json.dumps({"ok": report["ok"], "path": str(OUT), "scenarios": {k: v["status"] for k, v in report["scenarios"].items()}}, ensure_ascii=True))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
