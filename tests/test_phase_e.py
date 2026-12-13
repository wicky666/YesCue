"""Local Phase E regressions. All actors and upstream responses are fixtures."""
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from yescue.api.app import create_app
from yescue.domain_errors import ApprovalRequired
from yescue.endorsements import EndorsementService
from yescue.github.client import GitHubClient
from scripts.phase_e_fixture import Fixture
from yescue.identity import IdentityService


@pytest.fixture
def env(tmp_path, monkeypatch):
    monkeypatch.delenv("YESCUE_GITHUB_TOKEN", raising=False)
    app = create_app(database_path=tmp_path / "local.sqlite")
    with TestClient(app, base_url="http://127.0.0.1:8765") as c:
        c.headers["Origin"] = "http://127.0.0.1:3000"
        token = c.post("/v1/session", json={"code": app.state.pairing_code}).json()["csrf_token"]
        c.headers["X-CSRF-Token"] = token
        yield app, c
    app.state.yescue.engine.dispose()


def upstream(app):
    f = Fixture()
    app.state.github_client_factory = lambda: GitHubClient(token="fixture", transport=f)
    return f


def test_03_local_session_survives_missing_token(env):
    app,c = env
    r = c.get("/v1/github/account")
    assert r.status_code == 424 and r.json()["error"]["code"] == "GITHUB_AUTH_REQUIRED"
    assert c.get("/v1/profile").is_success


def test_18_no_claimed_consent(env):
    _,c = env
    r = c.post("/v1/discovery/peers",json=dict(peer_key="user-b",display_label="B",
        consent_note="Authorized pilot corpus",consent_confirmed=True,objects=[{"github_repo_id":"1"}]))
    assert r.status_code == 403
    assert c.get("/v1/discovery/peers").json()["items"] == []


@pytest.mark.parametrize("expected",[None,"800"])
def test_06_20_verified_object_and_replay(env,expected):
    app,c = env
    f = upstream(app)
    args = dict(full_name="sample/demo-800",expected_repo_id=expected)
    r = c.post("/v1/objects/resolve-github",json=args)
    assert r.status_code == 200
    body = dict(object_id=r.json()["object_id"],expected_version=0,idempotency_key=str(uuid4()))
    first = c.post("/v1/endorsements",json=body)
    assert first.is_success and not first.json()["replayed"]
    assert c.post("/v1/endorsements",json=body).json()["replayed"]
    assert c.post("/v1/objects/resolve-github",json={**args,"expected_repo_id":"801"}).status_code==409
    f.private=True
    assert c.post("/v1/objects/resolve-github",json=args).status_code==422


def test_same_key_two_clients(env):
    app,c = env
    key = uuid4()
    ids = []
    for name in ("First","Second"):
        secret = c.post("/v1/clients",json=dict(name=name,confirmed=True,request_write=True)).json()["secret"]
        with app.state.yescue.session_factory() as db:
            ctx=IdentityService(db).authenticate(secret)
            with pytest.raises(ApprovalRequired) as pending:
                EndorsementService(db).request_agent_endorse(ctx,url="https://example.org/",
                    expected_version=0,idempotency_key=key)
            ids.append(pending.value.request_id)
            db.commit()
    assert ids[0]!=ids[1]
    route="/v1/approvals/"
    assert c.post(route+f"endorse:{key}",json={"decision":"approve"}).status_code==409
    assert c.post(route+ids[1],json={"decision":"approve"}).is_success
    assert [r["request_id"] for r in c.get(route.rstrip("/")).json()["items"]]==[ids[0]]


def sync(c,key=None):
    args=dict(confirmed_subject="42", idempotency_key=key or str(uuid4()))
    res=c.post("/v1/imports/github",json=args)
    assert res.status_code==202
    return c.get("/v1/imports/github/"+res.json()["run_id"]).json()


def test_five_pages_replay_update_and_feedback(env):
    app,c=env
    f=upstream(app)
    key=str(uuid4())
    first=sync(c,key)
    assert first["status"]=="succeeded", first.get("error_code")
    assert first["counts"]["created"]==500 and f.calls==5
    assert sync(c,key)["run_id"]==first["run_id"] and f.calls==5
    assert c.put("/v1/feedback/800",json={"kind":"later"}).status_code==204
    f.size+=1
    second=sync(c)
    assert second["run_id"]!=first["run_id"] and f.calls==11
    assert second["counts"]["created"]==1 and second["counts"]["seen"]==501
    from yescue.mcp.runtime import McpRuntime,tool_discover
    runtime=McpRuntime(app.state.yescue.database_path)
    with pytest.MonkeyPatch.context() as patch:
        secret=c.post("/v1/clients",json={"name":"read","confirmed":True}).json()["secret"]
        patch.setenv("YESCUE_MCP_TOKEN",secret)
        for mode in ("auto","collaborative"):
            result=c.get("/v1/discover",params=dict(mode=mode)).json()
            mcp=tool_discover(runtime,mode=mode,client_factory=app.state.github_client_factory)
            for attr in ("status","source_kind","effective_filters","ignored_filters","items"):
                assert result[attr]==mcp[attr]
            assert [r["github_repo_id"] for r in result["items"]]==(["801"] if mode=="auto" else [])
    runtime.engine.dispose()
    snapshot=c.post("/v1/me/export").json()
    assert len(snapshot["endorsements"])==501 and snapshot["feedback"][0]["kind"]=="later"
    assert secret not in str(snapshot)
    assert c.delete("/v1/feedback/800").status_code==204
    assert len(c.get("/v1/discover").json()["items"])==2
    assert c.get("/v1/discover?max_stars=5").json()["items"]==[]


def test_rename_and_recreate(env):
    app,c=env
    f=upstream(app)
    def resolve():
        return c.post("/v1/objects/resolve-github",json={"full_name":f.name})
    oid=resolve().json()["object_id"]
    def save(v=0):
        return c.post("/v1/endorsements",json=dict(object_id=oid,expected_version=v,idempotency_key=str(uuid4()))).json()
    eid=save()["endorsement_id"]
    f.name="sample/renamed"
    assert resolve().json()["object_id"]==oid
    assert c.get("/v1/endorsements/"+eid).json()["object"]["url"].endswith("/renamed")
    assert c.post("/v1/endorsements/"+eid+"/revoke",json=dict(expected_version=1,idempotency_key=str(uuid4()))).is_success
    assert save(resolve().json()["revoked_version"])["endorsement_id"]==eid
    f.rid=777
    assert resolve().status_code==409


@pytest.mark.parametrize("status,expected",[(401,424),(503,503)])
def test_upstream_failure_keeps_local_session(env,status,expected):
    app,c=env
    f=upstream(app)
    f.fail=status
    assert c.get("/v1/github/account").status_code==expected
    assert c.get("/v1/profile").is_success
    f.fail=None
    assert c.get("/v1/github/account").is_success
