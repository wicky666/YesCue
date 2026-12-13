"""Collaborative filtering over authorized peer object sets (no LLM)."""

from __future__ import annotations

from dataclasses import dataclass

from unilike.graph.similarity import cosine_binary, jaccard


@dataclass(frozen=True)
class PeerSet:
    peer_id: str
    peer_key: str
    label: str
    object_ids: frozenset[str]
    meta_by_id: dict[str, dict[str, str | None]]


@dataclass(frozen=True)
class SimilarPeer:
    peer_id: str
    peer_key: str
    label: str
    jaccard: float
    cosine: float
    overlap: int


@dataclass(frozen=True)
class CollaborativeItem:
    object_id: str
    score: float
    support_count: int
    support_weight: float
    supporter_peer_keys: tuple[str, ...]
    full_name: str | None
    html_url: str | None


def rank_similar_peers(
    mine: set[str],
    peers: list[PeerSet],
    *,
    min_similarity: float = 0.05,
) -> list[SimilarPeer]:
    ranked: list[SimilarPeer] = []
    for peer in peers:
        jac = jaccard(mine, set(peer.object_ids))
        cos = cosine_binary(mine, set(peer.object_ids))
        if jac < min_similarity and cos < min_similarity:
            continue
        ranked.append(
            SimilarPeer(
                peer_id=peer.peer_id,
                peer_key=peer.peer_key,
                label=peer.label,
                jaccard=round(jac, 4),
                cosine=round(cos, 4),
                overlap=len(mine & set(peer.object_ids)),
            )
        )
    ranked.sort(key=lambda row: (-row.jaccard, -row.cosine, row.peer_key))
    return ranked


def collaborative_recommend(
    mine: set[str],
    peers: list[PeerSet],
    *,
    min_similarity: float = 0.05,
    limit: int = 10,
) -> tuple[list[SimilarPeer], list[CollaborativeItem]]:
    """
    Recommend objects that similar peers have and I do not.

    Score = sum of Jaccard(me, peer) over peers who hold the object (one peer once).
    """
    similar = rank_similar_peers(mine, peers, min_similarity=min_similarity)
    sim_by_id = {row.peer_id: row for row in similar}
    weights: dict[str, float] = {}
    supporters: dict[str, list[str]] = {}
    meta: dict[str, dict[str, str | None]] = {}

    for peer in peers:
        sim = sim_by_id.get(peer.peer_id)
        if sim is None:
            continue
        for object_id in peer.object_ids:
            if object_id in mine:
                continue
            weights[object_id] = weights.get(object_id, 0.0) + sim.jaccard
            supporters.setdefault(object_id, []).append(peer.peer_key)
            if object_id not in meta:
                meta[object_id] = peer.meta_by_id.get(object_id, {})

    items: list[CollaborativeItem] = []
    for object_id, weight in weights.items():
        peers_for = tuple(sorted(set(supporters.get(object_id, []))))
        info = meta.get(object_id, {})
        items.append(
            CollaborativeItem(
                object_id=object_id,
                score=round(weight, 4),
                support_count=len(peers_for),
                support_weight=round(weight, 4),
                supporter_peer_keys=peers_for,
                full_name=info.get("full_name"),
                html_url=info.get("html_url"),
            )
        )
    items.sort(key=lambda row: (-row.score, -row.support_count, row.object_id))
    return similar, items[: max(1, min(limit, 30))]
