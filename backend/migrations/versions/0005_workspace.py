"""Isola visitantes da demonstração e referências manuais entre mensagens e tarefas."""

import sqlalchemy as sa
from alembic import op

revision: str = "0005_workspace"
down_revision: str = "0004_auth_sessions"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    op.create_table(
        "demo_visitors",
        sa.Column(
            "owner_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
        ),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_demo_visitors_expires_at", "demo_visitors", ["expires_at"])
    op.create_unique_constraint("uq_tasks_owner_id_id", "tasks", ["owner_id", "id"])
    op.create_table(
        "message_tasks",
        sa.Column("owner_id", sa.Uuid(), primary_key=True),
        sa.Column("message_id", sa.Uuid(), primary_key=True),
        sa.Column("task_id", sa.Uuid(), primary_key=True),
        sa.ForeignKeyConstraint(
            ["owner_id", "task_id"],
            ["tasks.owner_id", "tasks.id"],
            name="fk_message_tasks_owned_task",
            ondelete="CASCADE",
        ),
    )


def downgrade() -> None:
    op.drop_table("message_tasks")
    op.drop_constraint("uq_tasks_owner_id_id", "tasks", type_="unique")
    op.drop_table("demo_visitors")
