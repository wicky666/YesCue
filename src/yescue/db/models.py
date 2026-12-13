"""SQLAlchemy models matching docs/design/DATA_MODEL.md."""

from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import uuid4

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import JSON

from yescue.db.base import Base


def _uuid() -> str:
    return str(uuid4())


class Identity(Base):
    __tablename__ = "identities"
    __table_args__ = (
        UniqueConstraint("provider", "provider_subject", name="uq_identities_provider_subject"),
        UniqueConstraint("owner_id", "id", name="uq_identities_owner_id"),
        CheckConstraint(
            "type IN ('local', 'github', 'agent')",
            name="ck_identities_type",
        ),
        CheckConstraint(
            "(type != 'local') OR (id = owner_id)",
            name="ck_identities_local_self",
        ),
        Index(
            "uq_identities_one_github_per_owner",
            "owner_id",
            unique=True,
            sqlite_where=text("type = 'github'"),
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    owner_id: Mapped[str] = mapped_column(String(36), nullable=False)
    type: Mapped[str] = mapped_column(String(16), nullable=False)
    provider: Mapped[str] = mapped_column(String(64), nullable=False)
    provider_subject: Mapped[str] = mapped_column(String(256), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class Credential(Base):
    __tablename__ = "credentials"
    __table_args__ = (
        ForeignKeyConstraint(
            ["owner_id", "writer_id"],
            ["identities.owner_id", "identities.id"],
            name="fk_credentials_writer",
        ),
        CheckConstraint("kind IN ('web', 'mcp')", name="ck_credentials_kind"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    owner_id: Mapped[str] = mapped_column(String(36), nullable=False)
    writer_id: Mapped[str] = mapped_column(String(36), nullable=False)
    kind: Mapped[str] = mapped_column(String(8), nullable=False)
    secret_hash: Mapped[str] = mapped_column(String(128), unique=True, nullable=False)
    scopes: Mapped[list[Any]] = mapped_column(JSON, nullable=False, default=list)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class ObjectRow(Base):
    __tablename__ = "objects"
    __table_args__ = (
        CheckConstraint("type IN ('repository', 'url')", name="ck_objects_type"),
        Index(
            "uq_objects_source_external_id",
            "source",
            "external_id",
            unique=True,
            sqlite_where=text("external_id IS NOT NULL"),
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    canonical_key: Mapped[str] = mapped_column(String(512), unique=True, nullable=False)
    type: Mapped[str] = mapped_column(String(16), nullable=False)
    source: Mapped[str] = mapped_column(String(32), nullable=False)
    external_id: Mapped[str | None] = mapped_column(String(128))
    url: Mapped[str] = mapped_column(String(2048), nullable=False)
    title: Mapped[str | None] = mapped_column(String(512))
    object_metadata: Mapped[dict[str, Any]] = mapped_column(
        "metadata", JSON, nullable=False, default=dict
    )
    observed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    aliases: Mapped[list[ObjectAlias]] = relationship(back_populates="object")


class ObjectAlias(Base):
    __tablename__ = "object_aliases"
    __table_args__ = (
        ForeignKeyConstraint(["object_id"], ["objects.id"], name="fk_aliases_object"),
        Index(
            "uq_object_aliases_current_key",
            "alias_key",
            unique=True,
            sqlite_where=text("valid_until IS NULL"),
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    object_id: Mapped[str] = mapped_column(String(36), nullable=False)
    alias_key: Mapped[str] = mapped_column(String(512), nullable=False)
    source: Mapped[str] = mapped_column(String(32), nullable=False)
    valid_from: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    valid_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    object: Mapped[ObjectRow] = relationship(back_populates="aliases")


class ImportRun(Base):
    __tablename__ = "import_runs"
    __table_args__ = (
        ForeignKeyConstraint(
            ["owner_id", "actor_id"],
            ["identities.owner_id", "identities.id"],
            name="fk_import_runs_actor",
        ),
        CheckConstraint(
            "status IN ('queued','running','succeeded','partial','failed','cancelled','interrupted')",
            name="ck_import_runs_status",
        ),
        Index(
            "uq_import_runs_active",
            "owner_id",
            "provider",
            unique=True,
            sqlite_where=text("status IN ('queued', 'running')"),
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    owner_id: Mapped[str] = mapped_column(String(36), nullable=False)
    actor_id: Mapped[str] = mapped_column(String(36), nullable=False)
    provider: Mapped[str] = mapped_column(String(32), nullable=False)
    scope: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False)
    page: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    counts: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    error_code: Mapped[str | None] = mapped_column(String(64))
    retry_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Dimension(Base):
    __tablename__ = "dimensions"

    key: Mapped[str] = mapped_column(String(64), primary_key=True)
    label: Mapped[str] = mapped_column(String(128), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)


class Endorsement(Base):
    __tablename__ = "endorsements"
    __table_args__ = (
        UniqueConstraint(
            "owner_id",
            "object_id",
            "source_type",
            name="uq_endorsements_owner_object_source",
        ),
        ForeignKeyConstraint(
            ["owner_id", "actor_id"],
            ["identities.owner_id", "identities.id"],
            name="fk_endorsements_actor",
        ),
        ForeignKeyConstraint(
            ["owner_id", "writer_id"],
            ["identities.owner_id", "identities.id"],
            name="fk_endorsements_writer",
        ),
        ForeignKeyConstraint(["object_id"], ["objects.id"], name="fk_endorsements_object"),
        ForeignKeyConstraint(
            ["last_seen_run_id"],
            ["import_runs.id"],
            name="fk_endorsements_last_seen_run",
        ),
        CheckConstraint(
            "source_type IN ('native_star','human_direct','user_directed_agent')",
            name="ck_endorsements_source_type",
        ),
        CheckConstraint("visibility = 'private'", name="ck_endorsements_visibility"),
        CheckConstraint("status IN ('active','revoked')", name="ck_endorsements_status"),
        CheckConstraint("version >= 1", name="ck_endorsements_version"),
        CheckConstraint(
            "(source_type != 'native_star') OR (reason IS NULL)",
            name="ck_endorsements_native_reason",
        ),
        Index("ix_endorsements_owner_status_updated", "owner_id", "status", "updated_at", "id"),
        Index("ix_endorsements_owner_source_occurred", "owner_id", "source_type", "occurred_at"),
        Index("ix_endorsements_last_seen_run", "last_seen_run_id"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    owner_id: Mapped[str] = mapped_column(String(36), nullable=False)
    actor_id: Mapped[str] = mapped_column(String(36), nullable=False)
    writer_id: Mapped[str] = mapped_column(String(36), nullable=False)
    object_id: Mapped[str] = mapped_column(String(36), nullable=False)
    source_type: Mapped[str] = mapped_column(String(32), nullable=False)
    source_event_id: Mapped[str | None] = mapped_column(String(128))
    reason: Mapped[str | None] = mapped_column(Text)
    visibility: Mapped[str] = mapped_column(String(16), nullable=False, default="private")
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="active")
    occurred_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    imported_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_seen_run_id: Mapped[str | None] = mapped_column(String(36))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)

    values: Mapped[list[EndorsementValue]] = relationship(
        back_populates="endorsement",
        cascade="all, delete-orphan",
    )
    history: Mapped[list[EndorsementHistory]] = relationship(
        back_populates="endorsement",
        cascade="all, delete-orphan",
    )


class EndorsementValue(Base):
    __tablename__ = "endorsement_values"
    __table_args__ = (
        ForeignKeyConstraint(
            ["endorsement_id"],
            ["endorsements.id"],
            name="fk_endorsement_values_endorsement",
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["dimension_key"],
            ["dimensions.key"],
            name="fk_endorsement_values_dimension",
        ),
        Index("ix_endorsement_values_dimension", "dimension_key", "endorsement_id"),
    )

    endorsement_id: Mapped[str] = mapped_column(String(36), primary_key=True)
    dimension_key: Mapped[str] = mapped_column(String(64), primary_key=True)

    endorsement: Mapped[Endorsement] = relationship(back_populates="values")


class EndorsementHistory(Base):
    __tablename__ = "endorsement_history"
    __table_args__ = (
        ForeignKeyConstraint(
            ["endorsement_id"],
            ["endorsements.id"],
            name="fk_endorsement_history_endorsement",
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["writer_id"],
            ["identities.id"],
            name="fk_endorsement_history_writer",
        ),
        CheckConstraint(
            "action IN ('create','update','revoke','restore')",
            name="ck_endorsement_history_action",
        ),
        UniqueConstraint("endorsement_id", "version", name="uq_endorsement_history_version"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    endorsement_id: Mapped[str] = mapped_column(String(36), nullable=False)
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    action: Mapped[str] = mapped_column(String(16), nullable=False)
    writer_id: Mapped[str] = mapped_column(String(36), nullable=False)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    changed_fields: Mapped[list[Any]] = mapped_column(JSON, nullable=False, default=list)

    endorsement: Mapped[Endorsement] = relationship(back_populates="history")


class WriteRequest(Base):
    __tablename__ = "write_requests"
    __table_args__ = (
        ForeignKeyConstraint(
            ["owner_id", "writer_id"],
            ["identities.owner_id", "identities.id"],
            name="fk_write_requests_writer",
        ),
        CheckConstraint(
            "operation IN ('endorse','revoke')",
            name="ck_write_requests_operation",
        ),
        CheckConstraint(
            "state IN ('pending','approved','rejected','consumed','expired')",
            name="ck_write_requests_state",
        ),
    )

    owner_id: Mapped[str] = mapped_column(String(36), primary_key=True)
    writer_id: Mapped[str] = mapped_column(String(36), primary_key=True)
    operation: Mapped[str] = mapped_column(String(16), primary_key=True)
    key: Mapped[str] = mapped_column(String(36), primary_key=True)
    payload_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    target_id: Mapped[str | None] = mapped_column(String(36))
    expected_version: Mapped[int | None] = mapped_column(Integer)
    pending_payload: Mapped[dict[str, Any] | None] = mapped_column(JSON)
    state: Mapped[str] = mapped_column(String(16), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    result_id: Mapped[str | None] = mapped_column(String(36))
    result_version: Mapped[int | None] = mapped_column(Integer)


class RequestKeyTombstone(Base):
    """HMAC of consumed idempotency keys after endorsement deletion."""

    __tablename__ = "request_key_tombstones"

    hmac: Mapped[str] = mapped_column(String(64), primary_key=True)
    owner_id: Mapped[str] = mapped_column(String(36), nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class AppMeta(Base):
    __tablename__ = "app_meta"

    key: Mapped[str] = mapped_column(String(64), primary_key=True)
    value: Mapped[str] = mapped_column(Text, nullable=False)


class DiscoveryPeer(Base):
    """Authorized peer corpus for collaborative discovery (owner-scoped)."""

    __tablename__ = "discovery_peers"
    __table_args__ = (
        UniqueConstraint("owner_id", "peer_key", name="uq_discovery_peers_owner_key"),
        Index("ix_discovery_peers_owner", "owner_id"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    owner_id: Mapped[str] = mapped_column(String(36), nullable=False)
    peer_key: Mapped[str] = mapped_column(String(128), nullable=False)
    display_label: Mapped[str] = mapped_column(String(256), nullable=False)
    consent_note: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    objects: Mapped[list[DiscoveryPeerObject]] = relationship(back_populates="peer")


class DiscoveryPeerObject(Base):
    __tablename__ = "discovery_peer_objects"
    __table_args__ = (
        ForeignKeyConstraint(["peer_id"], ["discovery_peers.id"], name="fk_peer_objects_peer"),
        UniqueConstraint("peer_id", "github_repo_id", name="uq_peer_object_repo"),
        Index("ix_discovery_peer_objects_peer", "peer_id"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    peer_id: Mapped[str] = mapped_column(String(36), nullable=False)
    github_repo_id: Mapped[str] = mapped_column(String(128), nullable=False)
    full_name: Mapped[str | None] = mapped_column(String(512))
    html_url: Mapped[str | None] = mapped_column(String(2048))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    peer: Mapped[DiscoveryPeer] = relationship(back_populates="objects")


class DiscoveryFeedback(Base):
    __tablename__ = "discovery_feedback"
    __table_args__ = (CheckConstraint("kind IN ('known','irrelevant','later')",
                                       name="ck_feedback_kind"),)

    owner_id: Mapped[str] = mapped_column(ForeignKey("identities.id"), primary_key=True)
    github_repo_id: Mapped[str] = mapped_column(String(24), primary_key=True)
    kind: Mapped[str] = mapped_column(String(16), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

