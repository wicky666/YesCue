"""Owner-private, reversible discovery feedback."""
from alembic import op
import sqlalchemy as sa

revision = "20261213_0004"
down_revision = "20261213_0003"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "discovery_feedback",
        sa.Column("owner_id", sa.String(36), sa.ForeignKey("identities.id"), primary_key=True),
        sa.Column("github_repo_id", sa.String(24), primary_key=True),
        sa.Column("kind", sa.String(16), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("kind IN ('known','irrelevant','later')", name="ck_feedback_kind"),
    )


def downgrade():
    op.drop_table("discovery_feedback")
