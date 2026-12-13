"""discovery peers for collaborative filtering

Revision ID: 20261213_0003
Revises: 20261212_0002
Create Date: 2026-12-13
"""

from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "20261213_0003"
down_revision: Union[str, Sequence[str], None] = "20261212_0002"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "discovery_peers",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("owner_id", sa.String(length=36), nullable=False),
        sa.Column("peer_key", sa.String(length=128), nullable=False),
        sa.Column("display_label", sa.String(length=256), nullable=False),
        sa.Column("consent_note", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("owner_id", "peer_key", name="uq_discovery_peers_owner_key"),
    )
    op.create_index("ix_discovery_peers_owner", "discovery_peers", ["owner_id"])

    op.create_table(
        "discovery_peer_objects",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("peer_id", sa.String(length=36), nullable=False),
        sa.Column("github_repo_id", sa.String(length=128), nullable=False),
        sa.Column("full_name", sa.String(length=512), nullable=True),
        sa.Column("html_url", sa.String(length=2048), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["peer_id"], ["discovery_peers.id"], name="fk_peer_objects_peer"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("peer_id", "github_repo_id", name="uq_peer_object_repo"),
    )
    op.create_index(
        "ix_discovery_peer_objects_peer",
        "discovery_peer_objects",
        ["peer_id"],
    )


def downgrade() -> None:
    op.drop_index("ix_discovery_peer_objects_peer", table_name="discovery_peer_objects")
    op.drop_table("discovery_peer_objects")
    op.drop_index("ix_discovery_peers_owner", table_name="discovery_peers")
    op.drop_table("discovery_peers")
