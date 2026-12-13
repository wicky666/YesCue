"""Warm, in-process REST search. No real account, network or personal files."""
import math
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter
from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy import insert

from yescue.api.app import create_app
from yescue.db.models import ObjectRow, Endorsement
from yescue.identity import IdentityService
from yescue.timeutil import utcnow


def run(path):
    app=create_app(database_path=path)
    try:
        with TestClient(app,base_url="http://127.0.0.1:8765") as c:
            c.headers["Origin"]="http://127.0.0.1:3000"
            c.post("/v1/session",json={"code":app.state.pairing_code}).raise_for_status()
            start=0
            for size in (500,5000,20000):
                with app.state.yescue.session_factory() as db:
                    owner=IdentityService(db).get_local_owner().id
                    now=utcnow()
                    objects=[]
                    edges=[]
                    for i in range(start,size):
                        oid=str(uuid4())
                        url=f"https://example.org/bench/{i}"
                        objects.append(dict(id=oid,canonical_key="web:"+url,type="url",source="web",url=url,created_at=now))
                        edges.append(dict(owner_id=owner,writer_id=owner,actor_id=owner,object_id=oid,
                            source_type="human_direct",created_at=now,updated_at=now,occurred_at=now,
                            reason="private sample" if i else "unique needle"))
                    db.execute(insert(ObjectRow),objects)
                    db.execute(insert(Endorsement),edges)
                    db.commit()
                start=size
                elapsed=[]
                for _ in range(33):
                    before=perf_counter()
                    r=c.get("/v1/endorsements",params={"q":"needle"})
                    assert r.status_code==200 and len(r.json()["items"])==1
                    elapsed.append((perf_counter()-before)*1000)
                timings=sorted(elapsed[3:])
                p95=timings[math.ceil(.95*len(timings))-1]
                print(f"n={size} runs=30 median={median(timings):.1f}ms p95={p95:.1f}ms")
                if size==500:
                    assert p95<500
    finally:
        app.state.yescue.engine.dispose()


if __name__=="__main__":
    with TemporaryDirectory() as tmp:
        run(Path(tmp)/"bench.sqlite3")
