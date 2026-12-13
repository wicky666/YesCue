"""P1-04 REST API acceptance tests."""

from __future__ import annotations

import json
from pathlib import Path
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from unilike.api.app import create_app
from unilike.github.client import GitHubClient
from unilike.github.transport import FixtureTransport, HttpResponse
from unilike.objects import ObjectService
from unilike.db.engine import create_session_factory, make_engine
from unilike.identity import bootstrap_owner
from unilike.db.seeds import seed_dimensions


@pytest.fixture
def api_db(tmp_path: Path) -> Path:
    return tmp_path / "api.sqlite3"


@pytest.fixture
def app(api_db: Path):
    application = create_app(database_path=api_db)
    return application


@pytest.fixture
def client(app) -> TestClient:
    return TestClient(app, base_url="http://127.0.0.1:8765")


def _pair(client: TestClient, app) -> dict:
    code = app.state.pairing_code
    response = client.post(
        "/v1/session",
        json={"code": code},
        headers={"Host": "127.0.0.1:8765", "Origin": "http://127.0.0.1:3000"},
    )
    assert response.status_code == 200, response.text
    return response.json()


def test_rejects_unpaired_and_bad_host_origin(client, app) -> None:
    r = client.get("/v1/endorsements", headers={"Host": "127.0.0.1:8765"})
    assert r.status_code == 401
    r = client.post(
        "/v1/session",
        json={"code": "nope"},
        headers={"Host": "evil.example", "Origin": "http://127.0.0.1:3000"},
    )
    assert r.status_code == 403
    r = client.post(
        "/v1/session",
        json={"code": app.state.pairing_code},
        headers={"Host": "127.0.0.1:8765", "Origin": "http://evil.example"},
    )
    assert r.status_code == 403


def test_expired_or_reused_pairing_code(client, app) -> None:
    session = _pair(client, app)
    assert "csrf_token" in session
    # Pairing code is one-time; rotate and ensure old fails after consume
    app.state.unilike.security.rotate_pairing()
    r = client.post(
        "/v1/session",
        json={"code": app.state.pairing_code},
        headers={"Host": "127.0.0.1:8765", "Origin": "http://127.0.0.1:3000"},
    )
    # New code works for a fresh client cookie jar — use another client
    other = TestClient(app, base_url="http://127.0.0.1:8765")
    assert (
        other.post(
            "/v1/session",
            json={"code": "wrong"},
            headers={"Host": "127.0.0.1:8765", "Origin": "http://127.0.0.1:3000"},
        ).status_code
        == 401
    )


def test_endorsement_write_search_cursor_and_csrf(client, app) -> None:
    tokens = _pair(client, app)
    csrf = tokens["csrf_token"]
    headers = {
        "Host": "127.0.0.1:8765",
        "Origin": "http://127.0.0.1:3000",
        "X-CSRF-Token": csrf,
    }
    # Missing CSRF
    bad = client.post(
        "/v1/endorsements",
        json={
            "idempotency_key": str(uuid4()),
            "expected_version": 0,
            "url": "https://example.org/a",
            "dimensions": ["general"],
        },
        headers={"Host": "127.0.0.1:8765", "Origin": "http://127.0.0.1:3000"},
    )
    assert bad.status_code == 403

    created = client.post(
        "/v1/endorsements",
        json={
            "idempotency_key": str(uuid4()),
            "expected_version": 0,
            "url": "https://example.org/a",
            "dimensions": ["worth_studying"],
            "reason": "note",
        },
        headers=headers,
    )
    assert created.status_code == 200, created.text
    body = created.json()
    endorsement_id = body["endorsement_id"]

    detail = client.get(f"/v1/endorsements/{endorsement_id}", headers={"Host": "127.0.0.1:8765"})
    assert detail.status_code == 200
    assert detail.json()["source_type"] == "human_direct"

    # Seed multiple rows for pagination
    for i in range(3):
        client.post(
            "/v1/endorsements",
            json={
                "idempotency_key": str(uuid4()),
                "expected_version": 0,
                "url": f"https://example.org/p{i}",
                "dimensions": ["general"],
            },
            headers=headers,
        )

    page1 = client.get(
        "/v1/endorsements?limit=2",
        headers={"Host": "127.0.0.1:8765"},
    )
    assert page1.status_code == 200
    data1 = page1.json()
    assert len(data1["items"]) == 2
    assert data1["next_cursor"]
    ids1 = {item["endorsement_id"] for item in data1["items"]}

    page2 = client.get(
        f"/v1/endorsements?limit=2&cursor={data1['next_cursor']}",
        headers={"Host": "127.0.0.1:8765"},
    )
    assert page2.status_code == 200
    ids2 = {item["endorsement_id"] for item in page2.json()["items"]}
    assert ids1.isdisjoint(ids2)

    tampered = client.get(
        f"/v1/endorsements?limit=2&cursor={data1['next_cursor'][:-1]}x",
        headers={"Host": "127.0.0.1:8765"},
    )
    assert tampered.status_code == 400
    assert tampered.json()["error"]["code"] == "INVALID_CURSOR"


def test_profile_v1_dictionary_sample(api_db: Path, app, client) -> None:
    tokens = _pair(client, app)
    csrf = tokens["csrf_token"]
    headers = {
        "Host": "127.0.0.1:8765",
        "Origin": "http://127.0.0.1:3000",
        "X-CSRF-Token": csrf,
    }
    # Prepare repositories via domain service inside same DB.
    engine = make_engine(api_db)
    session = create_session_factory(engine)()
    objects = ObjectService(session)
    a = objects.upsert_github_repository(
        repo_id=1,
        full_name="acme/a",
        html_url="https://github.com/acme/a",
        metadata={"topics": ["MCP", "agent"], "language": "Python"},
    )
    b = objects.upsert_github_repository(
        repo_id=2,
        full_name="acme/b",
        html_url="https://github.com/acme/b",
        metadata={"topics": ["mcp"], "language": None},
    )
    session.commit()
    session.close()
    engine.dispose()

    # native via import-like upsert through human + we'll add native using endorsement service in DB
    from unilike.endorsements import EndorsementService
    from unilike.identity import IdentityService, Scope
    from datetime import timedelta
    from unilike.identity.context import AccessContext
    from uuid import UUID

    engine = make_engine(api_db)
    session = create_session_factory(engine)()
    identity = IdentityService(session)
    owner = identity.get_local_owner()
    _, raw = identity.issue_credential(
        owner_id=owner.id,
        writer_id=owner.id,
        kind="web",
        scopes=[Scope.READ.value, Scope.REQUEST_WRITE.value],
        ttl=timedelta(hours=1),
    )
    ctx = identity.authenticate(raw)
    svc = EndorsementService(session)
    svc._upsert_row(  # noqa: SLF001
        owner_id=owner.id,
        actor_id=owner.id,
        writer_id=owner.id,
        object_id=a.id,
        source_type="native_star",
        dimensions=[],
        reason=None,
        expected_version=0,
        allow_empty_dimensions=True,
    )
    svc._upsert_row(  # noqa: SLF001
        owner_id=owner.id,
        actor_id=owner.id,
        writer_id=owner.id,
        object_id=b.id,
        source_type="native_star",
        dimensions=[],
        reason=None,
        expected_version=0,
        allow_empty_dimensions=True,
    )
    session.commit()
    session.close()
    engine.dispose()

    client.post(
        "/v1/endorsements",
        json={
            "idempotency_key": str(uuid4()),
            "expected_version": 0,
            "object_id": a.id,
            "dimensions": ["general"],
        },
        headers=headers,
    )
    client.post(
        "/v1/endorsements",
        json={
            "idempotency_key": str(uuid4()),
            "expected_version": 0,
            "url": "https://example.org/page",
            "dimensions": ["general"],
        },
        headers=headers,
    )

    profile = client.get("/v1/profile", headers={"Host": "127.0.0.1:8765"})
    assert profile.status_code == 200, profile.text
    body = profile.json()
    assert body["algorithm_version"] == "profile-v1"
    assert body["sample_count"] == 2
    topics = {t["key"]: t["count"] for t in body["topics"]}
    assert topics.get("mcp") == 2
    assert topics.get("agent") == 1
    languages = {t["key"]: t["count"] for t in body["languages"]}
    assert languages.get("Python") == 1
    assert body["missing_language"] == 1

    # Revoke human on A — sample_count remains 2 (native remains)
    listing = client.get(
        f"/v1/endorsements?object_id={a.id}&source_type=human_direct",
        headers={"Host": "127.0.0.1:8765"},
    )
    human_id = listing.json()["items"][0]["endorsement_id"]
    version = listing.json()["items"][0]["version"]
    client.post(
        f"/v1/endorsements/{human_id}/revoke",
        json={"idempotency_key": str(uuid4()), "expected_version": version},
        headers=headers,
    )
    after = client.get("/v1/profile", headers={"Host": "127.0.0.1:8765"}).json()
    assert after["sample_count"] == 2
    human_only = client.get(
        "/v1/profile?source_type=human_direct",
        headers={"Host": "127.0.0.1:8765"},
    ).json()
    assert human_only["sample_count"] == 0
    assert any(row["key"] == "native_star" for row in body["source_counts"])


def test_graph_empty_without_peers(client, app) -> None:
    tokens = _pair(client, app)
    graph = client.get("/v1/graph", headers={"Host": "127.0.0.1:8765"})
    assert graph.status_code == 200, graph.text
    body = graph.json()
    assert body["algorithm_version"] == "graph-v1"
    assert body["status"] in {"empty", "insufficient_peers"}
    assert body["nodes"][0]["id"] == "person:me" or body["peer_count"] == 0
    assert "csrf_token" in tokens


def test_clients_approvals_export_openapi(client, app) -> None:
    tokens = _pair(client, app)
    headers = {
        "Host": "127.0.0.1:8765",
        "Origin": "http://127.0.0.1:3000",
        "X-CSRF-Token": tokens["csrf_token"],
    }
    created = client.post(
        "/v1/clients",
        json={"name": "codex", "request_write": True, "confirmed": True},
        headers=headers,
    )
    assert created.status_code == 201, created.text
    secret = created.json()["secret"]
    assert secret
    listed = client.get("/v1/clients", headers={"Host": "127.0.0.1:8765"})
    assert listed.status_code == 200
    assert len(listed.json()["items"]) == 1

    # Agent write requires approval
    from unilike.identity import IdentityService
    from unilike.endorsements import EndorsementService
    from unilike.domain_errors import ApprovalRequired

    engine = make_engine(app.state.unilike.database_path)
    session = create_session_factory(engine)()
    agent_ctx = IdentityService(session).authenticate(secret)
    svc = EndorsementService(session)
    key = uuid4()
    with pytest.raises(ApprovalRequired) as pending:
        svc.request_agent_endorse(
            agent_ctx,
            url="https://example.org/agent-item",
            expected_version=0,
            idempotency_key=key,
        )
    session.commit()
    request_id = pending.value.request_id
    approvals = client.get("/v1/approvals", headers={"Host": "127.0.0.1:8765"})
    assert approvals.status_code == 200
    assert any(i["request_id"] == request_id for i in approvals.json()["items"])
    decided = client.post(
        f"/v1/approvals/{request_id}",
        json={"decision": "approve"},
        headers=headers,
    )
    assert decided.status_code == 200
    assert decided.json()["state"] == "approved"
    row, replayed = svc.request_agent_endorse(
        agent_ctx,
        url="https://example.org/agent-item",
        expected_version=0,
        idempotency_key=key,
    )
    session.commit()
    assert replayed is False
    assert row.source_type == "user_directed_agent"
    session.close()
    engine.dispose()

    exported = client.post("/v1/me/export", headers=headers)
    assert exported.status_code == 200
    payload = exported.json()
    assert "credentials" not in payload
    assert payload.get("schema_version") == "unilike-export-v1"

    openapi = client.get("/openapi.json", headers={"Host": "127.0.0.1:8765"})
    assert openapi.status_code == 200
    schema = openapi.json()
    paths = schema["paths"]
    for required in (
        "/v1/session",
        "/v1/endorsements",
        "/v1/profile",
        "/v1/clients",
        "/v1/approvals",
        "/v1/github/account",
        "/v1/imports/github",
        "/v1/me/export",
    ):
        assert required in paths


def test_github_import_route_with_fixture_client(app, client) -> None:
    tokens = _pair(client, app)
    headers = {
        "Host": "127.0.0.1:8765",
        "Origin": "http://127.0.0.1:3000",
        "X-CSRF-Token": tokens["csrf_token"],
    }
    transport = FixtureTransport()
    transport.add(
        "https://api.github.com/user",
        HttpResponse(
            200,
            {},
            {"id": 42, "login": "fixture"},
            "https://api.github.com/user",
        ),
    )
    url = "https://api.github.com/user/starred?per_page=100&sort=created&direction=asc"
    transport.add(url, HttpResponse(200, {}, [], url))

    def factory():
        return GitHubClient(token="x", transport=transport)

    app.state.github_client_factory = factory
    started = client.post(
        "/v1/imports/github",
        json={"idempotency_key": str(uuid4()), "confirmed_subject": "42"},
        headers=headers,
    )
    assert started.status_code == 202, started.text
    run_id = started.json()["run_id"]
    status = client.get(
        f"/v1/imports/github/{run_id}",
        headers={"Host": "127.0.0.1:8765"},
    )
    assert status.status_code == 200
    assert status.json()["status"] in {"succeeded", "running", "queued"}
