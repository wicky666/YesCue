"""Deterministic personal-match scoring (no group evidence)."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ScoreBreakdown:
    score: float
    jaccard: float
    language_bonus: float
    matched_topics: tuple[str, ...]
    reason_codes: tuple[str, ...]


def jaccard(a: set[str], b: set[str]) -> float:
    if not a and not b:
        return 0.0
    union = a | b
    if not union:
        return 0.0
    return len(a & b) / len(union)


def score_candidate(
    *,
    profile_topics: set[str],
    profile_languages: set[str],
    candidate_topics: set[str],
    candidate_language: str | None,
) -> ScoreBreakdown:
    jac = jaccard(profile_topics, candidate_topics)
    matched = tuple(sorted(profile_topics & candidate_topics))
    lang = (candidate_language or "").strip()
    language_bonus = 0.0
    reasons: list[str] = []
    if matched:
        reasons.append("topic_overlap")
    if lang and lang in profile_languages:
        language_bonus = 0.15
        reasons.append("language_match")
    if not reasons:
        reasons.append("weak_metadata")
    # Cap at 1.0; primary signal is Jaccard.
    score = min(1.0, jac + language_bonus)
    return ScoreBreakdown(
        score=round(score, 4),
        jaccard=round(jac, 4),
        language_bonus=language_bonus,
        matched_topics=matched,
        reason_codes=tuple(reasons),
    )
