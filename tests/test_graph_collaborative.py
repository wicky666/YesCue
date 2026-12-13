"""Collaborative filtering matches the product bipartite-graph example (no LLM)."""

from __future__ import annotations

from yescue.graph.collaborative import PeerSet, collaborative_recommend
from yescue.graph.similarity import cosine_binary, jaccard


def test_diagram_jaccard_recommends_project_e() -> None:
    # 你: FastMCP, Karakeep, Dify
    # 用户B: FastMCP, Karakeep, 项目E
    # 用户C: Dify, 项目D, 项目F
    mine = {"1", "2", "3"}
    peer_b = PeerSet(
        peer_id="b",
        peer_key="user-b",
        label="用户 B",
        object_ids=frozenset({"1", "2", "5"}),
        meta_by_id={
            "5": {"full_name": "example/project-e", "html_url": "https://github.com/example/project-e"}
        },
    )
    peer_c = PeerSet(
        peer_id="c",
        peer_key="user-c",
        label="用户 C",
        object_ids=frozenset({"3", "4", "6"}),
        meta_by_id={
            "4": {"full_name": "example/project-d", "html_url": None},
            "6": {"full_name": "example/project-f", "html_url": None},
        },
    )

    assert jaccard(mine, set(peer_b.object_ids)) == 0.5  # 2/4
    assert abs(jaccard(mine, set(peer_c.object_ids)) - (1 / 5)) < 1e-9
    assert cosine_binary(mine, set(peer_b.object_ids)) > 0

    similar, items = collaborative_recommend(mine, [peer_b, peer_c], min_similarity=0.05, limit=10)
    assert similar[0].peer_key == "user-b"
    assert items[0].object_id == "5"
    assert items[0].full_name == "example/project-e"
    assert items[0].supporter_peer_keys == ("user-b",)
    # D and F only from weaker peer C
    asserted_ids = {item.object_id for item in items}
    assert "5" in asserted_ids
    assert "4" in asserted_ids or "6" in asserted_ids


def test_peer_corpus_roundtrip(db_session, owner_web_context) -> None:
    from yescue.discovery.collaborative_service import CollaborativeDiscoverService
    from yescue.discovery.peers import PeerService
    from yescue.endorsements import EndorsementService
    from yescue.objects import ObjectService
    from yescue.timeutil import utcnow

    ctx, _ = owner_web_context
    objects = ObjectService(db_session)
    endorsements = EndorsementService(db_session)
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

    db_session.info["fixture_peer_keys"] = {"user-b"}
    peers = PeerService(db_session)
    peers.upsert_peer(
        ctx,
        peer_key="user-b",
        display_label="用户 B",
        consent_note="Pilot consent for local CF test",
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
    db_session.commit()

    result = CollaborativeDiscoverService(db_session).discover(ctx, limit=5)
    assert result["status"] == "ok"
    assert result["data_scope"] == "authorized_peers"
    assert result["items"][0]["github_repo_id"] == "5"
    assert result["items"][0]["full_name"] == "example/project-e"
    assert "No LLM" in result["items"][0]["explanation"]

    from yescue.graph.service import GraphService

    graph = GraphService(db_session).get_graph(ctx, object_limit=20)
    assert graph["status"] == "ok"
    assert graph["algorithm_version"] == "graph-v1"
    kinds = {node["kind"] for node in graph["nodes"]}
    assert kinds == {"person", "object"}
    early = graph["early_items"]
    assert early[0]["github_repo_id"] == "5"
    assert any(edge["target"] == "object:5" for edge in graph["edges"])
    # No session-independent authority is conferred by the stored consent note.
    db_session.info.clear()
    assert not peers.load_peer_sets(ctx)
    assert GraphService(db_session).get_graph(ctx)["peer_count"] == 0
    db_session.info["fixture_peer_keys"] = {"user-b"}
    peers.revoke_peer(ctx, peers.list_peers(ctx)[0]["peer_id"])
    assert peers.load_peer_sets(ctx) == []
