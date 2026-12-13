"""Set similarity helpers for user–object graphs."""

from __future__ import annotations

import math


def jaccard(a: set[str], b: set[str]) -> float:
    if not a and not b:
        return 0.0
    union = a | b
    if not union:
        return 0.0
    return len(a & b) / len(union)


def cosine_binary(a: set[str], b: set[str]) -> float:
    """Cosine similarity for binary incidence vectors over the union vocabulary."""
    if not a or not b:
        return 0.0
    inter = len(a & b)
    denom = math.sqrt(len(a) * len(b))
    if denom == 0:
        return 0.0
    return inter / denom
