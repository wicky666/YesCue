"""HTTP connectivity smoke: pair → likes/profile/discover/peers/MCP/export via Web proxy."""

from __future__ import annotations

import json
import os
import sys
import uuid
from http.cookiejar import CookieJar
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import HTTPCookieProcessor, Request, build_opener

WEB = os.environ.get("UNILIKE_WEB_ORIGIN", "http://127.0.0.1:3000").rstrip("/")
API = os.environ.get("UNILIKE_API_ORIGIN", "http://127.0.0.1:8765").rstrip("/")
PAIRING = os.environ.get("UNILIKE_PAIRING_CODE", "").strip()
E2E_DB = Path(__file__).resolve().parents[1] / "apps" / "web" / ".e2e" / "e2e.sqlite3"


class Client:
    def __init__(self, origin: str) -> None:
        self.origin = origin
        self.csrf: str | None = None
        self.opener = build_opener(HTTPCookieProcessor(CookieJar()))

    def call(
        self,
        method: str,
        path: str,
        *,
        body: dict | None = None,
        expect: int = 200,
    ) -> dict | list | None:
        data = None
        headers = {"Accept": "application/json", "Origin": self.origin}
        if body is not None:
            data = json.dumps(body).encode("utf-8")
            headers["Content-Type"] = "application/json"
        if self.csrf and method.upper() not in {"GET", "HEAD"}:
            headers["X-CSRF-Token"] = self.csrf
        req = Request(f"{self.origin}{path}", data=data, headers=headers, method=method)
        try:
            with self.opener.open(req, timeout=30) as resp:
                raw = resp.read().decode("utf-8")
                status = resp.status
        except HTTPError as exc:
            raw = exc.read().decode("utf-8")
            status = exc.code
        if status != expect:
            raise AssertionError(f"{method} {path} -> {status} (want {expect}): {raw[:500]}")
        if not raw or status == 204:
            return None
        return json.loads(raw)


def resolve_pairing() -> str:
    if PAIRING:
        return PAIRING
    path = os.path.join(os.path.dirname(__file__), "..", "apps", "web", ".e2e", "pairing.txt")
    path = os.path.abspath(path)
    if os.path.isfile(path):
        return open(path, encoding="utf-8").read().strip()
    raise SystemExit("Set UNILIKE_PAIRING_CODE or write apps/web/.e2e/pairing.txt")


def seed_github_known_set(db_path: Path) -> None:
    """Seed overlapping Stars so collaborative CF can recommend project-e."""
    from uuid import UUID

    from unilike.db.engine import create_session_factory, make_engine
    from unilike.discovery.peers import PeerService
    from unilike.endorsements import EndorsementService
    from unilike.identity.context import AccessContext
    from unilike.objects import ObjectService
    from unilike.timeutil import utcnow
    from sqlalchemy import select
    from unilike.db.models import Identity

    engine = make_engine(db_path)
    factory = create_session_factory(engine)
    session = factory()
    try:
        owner = session.scalars(
            select(Identity).where(Identity.type == "local")
        ).first()
        if owner is None:
            raise RuntimeError("no local owner in e2e db")
        oid = UUID(owner.id)
        ctx = AccessContext(
            owner_id=oid,
            actor_id=oid,
            writer_id=oid,
            scopes=frozenset({"read", "request_write"}),
            kind="web",
        )
        objects = ObjectService(session)
        endorsements = EndorsementService(session)
        for repo_id, name in [(1, "a/fastmcp"), (2, "a/karakeep"), (3, "a/dify")]:
            obj = objects.upsert_github_repository(
                repo_id=repo_id,
                full_name=name,
                html_url=f"https://github.com/{name}",
                metadata={"full_name": name, "topics": ["mcp"]},
                observed_at=utcnow(),
            )
            endorsements._upsert_row(  # noqa: SLF001
                owner_id=str(ctx.owner_id),
                actor_id=str(ctx.owner_id),
                writer_id=str(ctx.owner_id),
                object_id=obj.id,
                source_type="native_star",
                dimensions=[],
                reason=None,
                expected_version=0,
                allow_empty_dimensions=True,
            )
        PeerService(session).upsert_peer(
            ctx,
            peer_key="user-b",
            display_label="用户 B",
            consent_note="connectivity CF consent",
            consent_confirmed=True,
            objects=[
                {"github_repo_id": "1", "full_name": "a/fastmcp"},
                {"github_repo_id": "2", "full_name": "a/karakeep"},
                {
                    "github_repo_id": "5",
                    "full_name": "example/project-e",
                    "html_url": "https://github.com/example/project-e",
                },
            ],
        )
        session.commit()
    finally:
        session.close()


def main() -> int:
    code = resolve_pairing()
    # Prefer Web proxy (same path as browser); fall back to API if proxy fails health.
    origin = WEB
    try:
        Client(WEB).call("GET", "/healthz")
    except Exception:
        origin = API
        Client(API).call("GET", "/healthz")

    c = Client(origin)
    session = c.call("POST", "/v1/session", body={"code": code})
    assert isinstance(session, dict)
    c.csrf = str(session["csrf_token"])
    print("OK pair")

    likes = c.call("GET", "/v1/endorsements?limit=5")
    assert isinstance(likes, dict) and "items" in likes
    print(f"OK likes items={len(likes['items'])}")

    endorse = c.call(
        "POST",
        "/v1/endorsements",
        body={
            "url": f"https://example.org/connectivity-{uuid.uuid4().hex[:8]}",
            "dimensions": ["worth_studying"],
            "reason": "connectivity smoke",
            "expected_version": 0,
            "idempotency_key": str(uuid.uuid4()),
        },
    )
    assert isinstance(endorse, dict) and endorse.get("endorsement_id")
    print("OK endorse")

    profile = c.call("GET", "/v1/profile")
    assert isinstance(profile, dict) and profile.get("algorithm_version")
    print(f"OK profile {profile.get('algorithm_version')}")

    discover = c.call("GET", "/v1/discover?mode=personal&limit=5")
    assert isinstance(discover, dict) and "status" in discover
    print(f"OK discover personal status={discover.get('status')} mode={discover.get('mode')}")

    peer = c.call(
        "POST",
        "/v1/discovery/peers",
        body={
            "peer_key": "connectivity-b",
            "display_label": "Connectivity B",
            "consent_note": "connectivity smoke consent",
            "consent_confirmed": True,
            "objects": [
                {"github_repo_id": "1", "full_name": "example/fastmcp"},
                {"github_repo_id": "5", "full_name": "example/project-e"},
            ],
        },
    )
    assert isinstance(peer, dict) and peer.get("peer_id")
    print(f"OK peer {peer.get('peer_key')}")

    peers = c.call("GET", "/v1/discovery/peers")
    assert isinstance(peers, dict) and any(p.get("peer_key") == "connectivity-b" for p in peers["items"])
    print("OK peer list")

    if E2E_DB.is_file():
        seed_github_known_set(E2E_DB)
        print("OK seed github known + user-b peer")
        collab = c.call("GET", "/v1/discover?mode=collaborative&limit=5")
        assert isinstance(collab, dict) and collab.get("mode") == "collaborative"
        assert collab.get("status") == "ok", collab
        assert collab.get("items") and collab["items"][0].get("github_repo_id") == "5"
        print(
            f"OK CF recommends project-e score={collab['items'][0].get('score')} "
            f"explain={str(collab['items'][0].get('explanation'))[:80]}"
        )
    else:
        collab = c.call("GET", "/v1/discover?mode=collaborative&limit=5")
        assert isinstance(collab, dict) and collab.get("mode") == "collaborative"
        print(
            f"OK discover collaborative status={collab.get('status')} "
            f"scope={collab.get('data_scope')} (no e2e db seed)"
        )

    client = c.call(
        "POST",
        "/v1/clients",
        body={"name": "connectivity-mcp", "request_write": False, "confirmed": True},
        expect=201,
    )
    assert isinstance(client, dict) and client.get("secret")
    print("OK mcp client create")

    clients = c.call("GET", "/v1/clients")
    assert isinstance(clients, dict) and clients.get("items") is not None
    print(f"OK mcp clients n={len(clients['items'])}")

    approvals = c.call("GET", "/v1/approvals")
    assert isinstance(approvals, dict) and "items" in approvals
    print("OK approvals")

    export = c.call("POST", "/v1/me/export", body={})
    assert isinstance(export, dict) and export.get("schema_version")
    print("OK export")

    c.call(
        "DELETE",
        f"/v1/discovery/peers/{peer['peer_id']}",
    )
    print("OK peer revoke")

    print("CONNECTIVITY_SMOKE_OK origin=" + origin)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:  # noqa: BLE001
        print(f"CONNECTIVITY_SMOKE_FAIL: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc
