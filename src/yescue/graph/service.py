"""Build an explainable bipartite value graph for UI and agents (no LLM)."""

from __future__ import annotations

from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from yescue.db.models import Endorsement, ObjectRow
from yescue.discovery.known import build_known_set
from yescue.discovery.peers import PeerService
from yescue.graph.collaborative import collaborative_recommend
from yescue.identity.context import AccessContext
from yescue.timeutil import utcnow

ALGORITHM_VERSION = "graph-v1"


class GraphService:
    def __init__(self, session: Session) -> None:
        self.session = session
        self.peers = PeerService(session)

    def get_graph(
        self,
        ctx: AccessContext,
        *,
        min_similarity: float = 0.05,
        object_limit: int = 60,
    ) -> dict[str, Any]:
        min_similarity = max(0.0, min(min_similarity, 1.0))
        object_limit = max(8, min(object_limit, 120))
        known = build_known_set(self.session, ctx)
        mine = set(known.github_repo_ids)
        peer_sets = self.peers.load_peer_sets(ctx)
        similar, early_items = (
            collaborative_recommend(
                mine, peer_sets, min_similarity=min_similarity, limit=min(30, object_limit)
            )
            if peer_sets and mine
            else ([], [])
        )
        sim_by_key = {row.peer_key: row for row in similar}
        early_ids = {item.object_id for item in early_items}

        titles = self._titles_for(mine)
        object_meta: dict[str, dict[str, str | None]] = {
            oid: {"full_name": titles.get(oid), "html_url": None} for oid in mine
        }
        holders: dict[str, set[str]] = {oid: {"me"} for oid in mine}
        for peer in peer_sets:
            for oid in peer.object_ids:
                holders.setdefault(oid, set()).add(peer.peer_key)
                if oid not in object_meta:
                    info = peer.meta_by_id.get(oid, {})
                    object_meta[oid] = {
                        "full_name": info.get("full_name"),
                        "html_url": info.get("html_url"),
                    }

        ranked_ids = list(mine) + [item.object_id for item in early_items]
        extras = [oid for oid in object_meta if oid not in ranked_ids]
        ranked_ids.extend(extras)
        shown = ranked_ids[:object_limit]
        shown_set = set(shown)

        person_nodes: list[dict[str, Any]] = [
            {
                "id": "person:me",
                "kind": "person",
                "role": "self",
                "label": "You",
                "peer_key": "me",
                "object_count": len(mine),
                "jaccard": 1.0,
                "cosine": 1.0,
                "overlap": len(mine),
            }
        ]
        for peer in peer_sets:
            sim = sim_by_key.get(peer.peer_key)
            person_nodes.append(
                {
                    "id": f"person:{peer.peer_key}",
                    "kind": "person",
                    "role": "peer",
                    "label": peer.label,
                    "peer_key": peer.peer_key,
                    "object_count": len(peer.object_ids),
                    "jaccard": sim.jaccard if sim else 0.0,
                    "cosine": sim.cosine if sim else 0.0,
                    "overlap": sim.overlap if sim else len(mine & set(peer.object_ids)),
                }
            )

        object_nodes: list[dict[str, Any]] = []
        for oid in shown:
            info = object_meta.get(oid, {})
            seen = oid in mine
            object_nodes.append(
                {
                    "id": f"object:{oid}",
                    "kind": "object",
                    "object_id": oid,
                    "label": info.get("full_name") or oid,
                    "url": info.get("html_url")
                    or (
                        f"https://github.com/{info.get('full_name')}"
                        if info.get("full_name")
                        else None
                    ),
                    "seen": seen,
                    "early": oid in early_ids,
                    "holder_count": len(holders.get(oid, set())),
                }
            )

        edges: list[dict[str, str]] = []
        signals = self.session.execute(
            select(ObjectRow.external_id, Endorsement.source_type)
            .join(Endorsement, Endorsement.object_id == ObjectRow.id)
            .where(Endorsement.owner_id == str(ctx.owner_id), Endorsement.status == "active",
                   ObjectRow.external_id.in_(shown_set & mine)).distinct()
        )
        for oid, source_type in signals:
            edges.append({"source": "person:me", "target": f"object:{oid}", "kind": source_type})
        for peer in peer_sets:
            for oid in peer.object_ids:
                if oid not in shown_set:
                    continue
                edges.append(
                    {
                        "source": f"person:{peer.peer_key}",
                        "target": f"object:{oid}",
                        "kind": "peer_interest",
                    }
                )

        if peer_sets and mine:
            data_scope = "authorized_peers"
            status = "ok" if early_items else "insufficient_candidates"
            message = None if early_items else (
                "Graph built, but similar peers have no unseen projects to surface."
                if similar
                else "No peer overlapped your known set above the similarity threshold."
            )
        elif peer_sets and not mine:
            data_scope = "authorized_peers"
            status = "insufficient_profile"
            message = "Import Stars or endorsements to place yourself on the graph."
        elif mine:
            data_scope = "personal"
            status = "insufficient_peers"
            message = (
                "Your objects are shown. Add consented peer corpora to unlock "
                "early discovery edges."
            )
        else:
            data_scope = "personal"
            status = "empty"
            message = "Import Stars or add a peer corpus to draw the value graph."

        return {
            "status": status,
            "algorithm_version": ALGORITHM_VERSION,
            "data_scope": data_scope,
            "as_of": utcnow().isoformat().replace("+00:00", "Z"),
            "message": message,
            "known_count": len(mine),
            "peer_count": len(peer_sets),
            "nodes": person_nodes + object_nodes,
            "edges": edges,
            "similar_peers": [
                {
                    "peer_key": row.peer_key,
                    "label": row.label,
                    "jaccard": row.jaccard,
                    "cosine": row.cosine,
                    "overlap": row.overlap,
                }
                for row in similar
            ],
            "early_items": [
                {
                    "github_repo_id": item.object_id,
                    "full_name": item.full_name,
                    "url": item.html_url
                    or (f"https://github.com/{item.full_name}" if item.full_name else None),
                    "score": item.score,
                    "support_count": item.support_count,
                    "supporter_peer_keys": list(item.supporter_peer_keys),
                    "explanation": (
                        f"Early candidate: {item.support_count} similar peer(s) hold it "
                        f"and you do not. Weighted Jaccard={item.score}. No LLM."
                    ),
                }
                for item in early_items
            ],
        }

    def _titles_for(self, github_repo_ids: set[str]) -> dict[str, str]:
        if not github_repo_ids:
            return {}
        rows = self.session.scalars(
            select(ObjectRow).where(ObjectRow.external_id.in_(list(github_repo_ids)))
        ).all()
        titles: dict[str, str] = {}
        for obj in rows:
            if not obj.external_id:
                continue
            meta = obj.object_metadata or {}
            name = meta.get("full_name") or obj.title
            if name:
                titles[str(obj.external_id)] = str(name)
        return titles
