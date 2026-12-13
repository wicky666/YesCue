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

WEB = os.environ.get("YESCUE_WEB_ORIGIN", "http://127.0.0.1:3000").rstrip("/")
API = os.environ.get("YESCUE_API_ORIGIN", "http://127.0.0.1:8765").rstrip("/")
PAIRING = os.environ.get("YESCUE_PAIRING_CODE", "").strip()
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
    raise SystemExit("Set YESCUE_PAIRING_CODE or write apps/web/.e2e/pairing.txt")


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

    peers = c.call("GET", "/v1/discovery/peers")
    assert peers["items"] == []
    collab = c.call("GET", "/v1/discover?mode=collaborative&limit=5")
    assert collab["items"] == []
    print("OK no unverified contributions")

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



    print("CONNECTIVITY_SMOKE_OK origin=" + origin)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:  # noqa: BLE001
        print(f"CONNECTIVITY_SMOKE_FAIL: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc
