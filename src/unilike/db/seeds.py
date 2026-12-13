"""Idempotent reference data."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from unilike.db.models import Dimension

DIMENSION_SEEDS: tuple[tuple[str, str, str], ...] = (
    ("general", "一般认可", "Default one-click endorsement"),
    ("technical_value", "技术价值", "Technical merit worth noting"),
    ("commercial_potential", "商业潜力", "Commercial or product potential"),
    ("worth_studying", "值得研究", "Worth deeper study"),
    ("used_in_practice", "实际使用", "Used in real work"),
    ("useful", "有帮助", "Generally useful"),
)


def seed_dimensions(session: Session) -> int:
    """Insert missing dimension rows. Returns number of rows inserted."""
    existing = set(session.scalars(select(Dimension.key)).all())
    inserted = 0
    for key, label, description in DIMENSION_SEEDS:
        if key in existing:
            continue
        session.add(Dimension(key=key, label=label, description=description))
        inserted += 1
    session.flush()
    return inserted
