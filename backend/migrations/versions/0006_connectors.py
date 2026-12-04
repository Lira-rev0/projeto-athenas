"""Separates connector credentials and consent attempts from OIDC sessions."""

import sqlalchemy as sa
from alembic import op

revision = "0006_connectors"
down_revision = "0005_workspace"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "connector_attempts",
        sa.Column("state_hash", sa.String(64), primary_key=True),
        sa.Column(
            "owner_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False
        ),
        sa.Column("session_hash", sa.String(64), nullable=False),
        sa.Column("provider", sa.String(12), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_connector_attempts_expires_at", "connector_attempts", ["expires_at"])
    op.create_table(
        "connector_grants",
        sa.Column(
            "owner_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
        ),
        sa.Column("provider", sa.String(12), primary_key=True),
        sa.Column("ciphertext", sa.LargeBinary(), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("connector_grants")
    op.drop_table("connector_attempts")
