"""import runs endorsements dimensions history write requests

Revision ID: 20261212_0002
Revises: 20261212_0001
Create Date: 2026-12-12
"""

from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "20261212_0002"
down_revision: Union[str, Sequence[str], None] = "20261212_0001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_DIMENSIONS = (
    ("general", "一般认可", "Default one-click endorsement"),
    ("technical_value", "技术价值", "Technical merit worth noting"),
    ("commercial_potential", "商业潜力", "Commercial or product potential"),
    ("worth_studying", "值得研究", "Worth deeper study"),
    ("used_in_practice", "实际使用", "Used in real work"),
    ("useful", "有帮助", "Generally useful"),
)


def upgrade() -> None:
    op.create_table(
        "import_runs",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("owner_id", sa.String(length=36), nullable=False),
        sa.Column("actor_id", sa.String(length=36), nullable=False),
        sa.Column("provider", sa.String(length=32), nullable=False),
        sa.Column("scope", sa.String(length=64), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("page", sa.Integer(), nullable=False),
        sa.Column("counts", sa.JSON(), nullable=False),
        sa.Column("error_code", sa.String(length=64), nullable=True),
        sa.Column("retry_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "status IN ('queued','running','succeeded','partial','failed','cancelled','interrupted')",
            name="ck_import_runs_status",
        ),
        sa.ForeignKeyConstraint(
            ["owner_id", "actor_id"],
            ["identities.owner_id", "identities.id"],
            name="fk_import_runs_actor",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.execute(
        "CREATE UNIQUE INDEX uq_import_runs_active "
        "ON import_runs (owner_id, provider) "
        "WHERE status IN ('queued', 'running')"
    )

    op.create_table(
        "dimensions",
        sa.Column("key", sa.String(length=64), nullable=False),
        sa.Column("label", sa.String(length=128), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.PrimaryKeyConstraint("key"),
    )
    op.bulk_insert(
        sa.table(
            "dimensions",
            sa.column("key", sa.String),
            sa.column("label", sa.String),
            sa.column("description", sa.Text),
        ),
        [{"key": k, "label": l, "description": d} for k, l, d in _DIMENSIONS],
    )

    op.create_table(
        "endorsements",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("owner_id", sa.String(length=36), nullable=False),
        sa.Column("actor_id", sa.String(length=36), nullable=False),
        sa.Column("writer_id", sa.String(length=36), nullable=False),
        sa.Column("object_id", sa.String(length=36), nullable=False),
        sa.Column("source_type", sa.String(length=32), nullable=False),
        sa.Column("source_event_id", sa.String(length=128), nullable=True),
        sa.Column("reason", sa.Text(), nullable=True),
        sa.Column("visibility", sa.String(length=16), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("occurred_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("imported_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_seen_run_id", sa.String(length=36), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.CheckConstraint(
            "source_type IN ('native_star','human_direct','user_directed_agent')",
            name="ck_endorsements_source_type",
        ),
        sa.CheckConstraint("visibility = 'private'", name="ck_endorsements_visibility"),
        sa.CheckConstraint("status IN ('active','revoked')", name="ck_endorsements_status"),
        sa.CheckConstraint("version >= 1", name="ck_endorsements_version"),
        sa.CheckConstraint(
            "(source_type != 'native_star') OR (reason IS NULL)",
            name="ck_endorsements_native_reason",
        ),
        sa.ForeignKeyConstraint(
            ["owner_id", "actor_id"],
            ["identities.owner_id", "identities.id"],
            name="fk_endorsements_actor",
        ),
        sa.ForeignKeyConstraint(
            ["owner_id", "writer_id"],
            ["identities.owner_id", "identities.id"],
            name="fk_endorsements_writer",
        ),
        sa.ForeignKeyConstraint(["object_id"], ["objects.id"], name="fk_endorsements_object"),
        sa.ForeignKeyConstraint(
            ["last_seen_run_id"],
            ["import_runs.id"],
            name="fk_endorsements_last_seen_run",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "owner_id",
            "object_id",
            "source_type",
            name="uq_endorsements_owner_object_source",
        ),
    )
    op.create_index(
        "ix_endorsements_owner_status_updated",
        "endorsements",
        ["owner_id", "status", "updated_at", "id"],
    )
    op.create_index(
        "ix_endorsements_owner_source_occurred",
        "endorsements",
        ["owner_id", "source_type", "occurred_at"],
    )
    op.create_index("ix_endorsements_last_seen_run", "endorsements", ["last_seen_run_id"])

    op.create_table(
        "endorsement_values",
        sa.Column("endorsement_id", sa.String(length=36), nullable=False),
        sa.Column("dimension_key", sa.String(length=64), nullable=False),
        sa.ForeignKeyConstraint(
            ["dimension_key"],
            ["dimensions.key"],
            name="fk_endorsement_values_dimension",
        ),
        sa.ForeignKeyConstraint(
            ["endorsement_id"],
            ["endorsements.id"],
            name="fk_endorsement_values_endorsement",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("endorsement_id", "dimension_key"),
    )
    op.create_index(
        "ix_endorsement_values_dimension",
        "endorsement_values",
        ["dimension_key", "endorsement_id"],
    )

    op.create_table(
        "endorsement_history",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("endorsement_id", sa.String(length=36), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("action", sa.String(length=16), nullable=False),
        sa.Column("writer_id", sa.String(length=36), nullable=False),
        sa.Column("occurred_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("changed_fields", sa.JSON(), nullable=False),
        sa.CheckConstraint(
            "action IN ('create','update','revoke','restore')",
            name="ck_endorsement_history_action",
        ),
        sa.ForeignKeyConstraint(
            ["endorsement_id"],
            ["endorsements.id"],
            name="fk_endorsement_history_endorsement",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["writer_id"],
            ["identities.id"],
            name="fk_endorsement_history_writer",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("endorsement_id", "version", name="uq_endorsement_history_version"),
    )

    op.create_table(
        "write_requests",
        sa.Column("owner_id", sa.String(length=36), nullable=False),
        sa.Column("writer_id", sa.String(length=36), nullable=False),
        sa.Column("operation", sa.String(length=16), nullable=False),
        sa.Column("key", sa.String(length=36), nullable=False),
        sa.Column("payload_hash", sa.String(length=64), nullable=False),
        sa.Column("target_id", sa.String(length=36), nullable=True),
        sa.Column("expected_version", sa.Integer(), nullable=True),
        sa.Column("pending_payload", sa.JSON(), nullable=True),
        sa.Column("state", sa.String(length=16), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("result_id", sa.String(length=36), nullable=True),
        sa.Column("result_version", sa.Integer(), nullable=True),
        sa.CheckConstraint(
            "operation IN ('endorse','revoke')",
            name="ck_write_requests_operation",
        ),
        sa.CheckConstraint(
            "state IN ('pending','approved','rejected','consumed','expired')",
            name="ck_write_requests_state",
        ),
        sa.ForeignKeyConstraint(
            ["owner_id", "writer_id"],
            ["identities.owner_id", "identities.id"],
            name="fk_write_requests_writer",
        ),
        sa.PrimaryKeyConstraint("owner_id", "writer_id", "operation", "key"),
    )

    op.create_table(
        "request_key_tombstones",
        sa.Column("hmac", sa.String(length=64), nullable=False),
        sa.Column("owner_id", sa.String(length=36), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("hmac"),
    )
    op.create_index(
        "ix_request_key_tombstones_owner_id",
        "request_key_tombstones",
        ["owner_id"],
    )

    op.create_table(
        "app_meta",
        sa.Column("key", sa.String(length=64), nullable=False),
        sa.Column("value", sa.Text(), nullable=False),
        sa.PrimaryKeyConstraint("key"),
    )


def downgrade() -> None:
    op.drop_table("app_meta")
    op.drop_table("request_key_tombstones")
    op.drop_table("write_requests")
    op.drop_table("endorsement_history")
    op.drop_table("endorsement_values")
    op.drop_table("endorsements")
    op.drop_table("dimensions")
    op.drop_table("import_runs")
