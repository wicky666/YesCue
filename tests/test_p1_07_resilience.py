"""P1-07.02 resilience: migration round-trip, concurrent endorse, clear isolation."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from uuid import uuid4

from fastapi.testclient import TestClient

from unilike.api.app import create_app
from unilike.db.engine import create_session_factory, make_engine
from unilike.db.migrate import upgrade_head
from unilike.db.seeds import seed_dimensions
from unilike.identity import bootstrap_owner


def _pair(client: TestClient, app) -> dict:
    response = client.post(
        "/v1/session",
        json={"code": app.state.pairing_code},
        headers={"Host": "127.0.0.1:8765", "Origin": "http://127.0.0.1:3000"},
    )
    assert response.status_code == 200, response.text
    return response.json()


def test_upgrade_head_idempotent(tmp_path: Path) -> None:
    db = tmp_path / "mig.sqlite3"
    upgrade_head(database_path=db)
    upgrade_head(database_path=db)
    engine = make_engine(db)
    session = create_session_factory(engine)()
    bootstrap_owner(session)
    seed_dimensions(session)
    session.commit()
    session.close()
    engine.dispose()
    assert db.exists()


def test_concurrent_human_endorse_same_url(tmp_path: Path) -> None:
    db = tmp_path / "conc.sqlite3"
    app = create_app(database_path=db)
    client = TestClient(app, base_url="http://127.0.0.1:8765")
    tokens = _pair(client, app)
    headers = {
        "Host": "127.0.0.1:8765",
        "Origin": "http://127.0.0.1:3000",
        "X-CSRF-Token": tokens["csrf_token"],
    }

    def once(i: int) -> int:
        r = client.post(
            "/v1/endorsements",
            json={
                "idempotency_key": str(uuid4()),
                "expected_version": 0,
                "url": "https://example.org/concurrent",
                "dimensions": ["worth_studying"],
                "reason": f"worker-{i}",
            },
            headers=headers,
        )
        return r.status_code

    with ThreadPoolExecutor(max_workers=4) as pool:
        codes = list(pool.map(once, range(4)))
    # Exactly one create wins at expected_version=0; others conflict — no duplicates.
    assert any(c == 200 for c in codes)
    assert all(c in {200, 409} for c in codes)
    listed = client.get("/v1/endorsements?q=concurrent", headers={"Host": "127.0.0.1:8765"})
    assert listed.status_code == 200
    items = [
        i
        for i in listed.json()["items"]
        if i["object"]["url"] == "https://example.org/concurrent"
    ]
    assert len(items) == 1


def test_export_has_no_secrets_and_clear_needs_confirm(tmp_path: Path) -> None:
    db = tmp_path / "clear.sqlite3"
    app = create_app(database_path=db)
    client = TestClient(app, base_url="http://127.0.0.1:8765")
    tokens = _pair(client, app)
    headers = {
        "Host": "127.0.0.1:8765",
        "Origin": "http://127.0.0.1:3000",
        "X-CSRF-Token": tokens["csrf_token"],
    }
    client.post(
        "/v1/endorsements",
        json={
            "idempotency_key": str(uuid4()),
            "expected_version": 0,
            "url": "https://example.org/export-me",
            "dimensions": ["general"],
        },
        headers=headers,
    )
    exported = client.post("/v1/me/export", headers=headers)
    assert exported.status_code == 200
    payload = exported.json()
    blob = __import__("json").dumps(payload).lower()
    assert "credentials" not in payload
    assert '"secret"' not in blob

    denied = client.delete("/v1/me", headers=headers)
    assert denied.status_code in {400, 401, 403}
    ok = client.delete(
        "/v1/me",
        headers={**headers, "X-Confirm-Code": app.state.confirm_code},
    )
    assert ok.status_code == 204
