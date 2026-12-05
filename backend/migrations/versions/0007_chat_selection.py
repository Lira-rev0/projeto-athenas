"""Persiste seleção de conversas e a origem dos vínculos sem armazenar mensagens."""

import sqlalchemy as sa
from alembic import op

revision = "0007_chat_selection"
down_revision = "0006_connectors"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "chat_selections",
        sa.Column(
            "owner_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
        ),
        sa.Column("space_name", sa.String(160), primary_key=True),
    )
    op.add_column(
        "message_tasks", sa.Column("source", sa.String(12), server_default="gmail", nullable=False)
    )
    op.add_column("message_tasks", sa.Column("chat_space", sa.String(160), nullable=True))


def downgrade() -> None:
    op.drop_column("message_tasks", "chat_space")
    op.drop_column("message_tasks", "source")
    op.drop_table("chat_selections")
