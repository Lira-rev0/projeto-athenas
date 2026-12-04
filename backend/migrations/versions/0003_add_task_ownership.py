"""Cria usuarios e preserva tarefas antigas sem proprietario."""

import sqlalchemy as sa
from alembic import op

revision: str = "0003_add_task_ownership"
down_revision: str | None = "0002_create_tasks"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("email", sa.String(254), nullable=False),
        sa.Column("display_name", sa.String(200), nullable=True),
        sa.Column("google_sub", sa.String(255, collation="C"), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.CheckConstraint("email ~ '^[^[:space:]@]+@[^[:space:]@]+$'", name="ck_users_email"),
        sa.CheckConstraint("display_name ~ '[^[:space:]]'", name="ck_users_display_name"),
        sa.CheckConstraint("google_sub ~ '^[!-~]+$'", name="ck_users_google_sub"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("google_sub", name="uq_users_google_sub"),
    )
    op.add_column("tasks", sa.Column("owner_id", sa.Uuid(), nullable=True))
    op.create_foreign_key(
        "fk_tasks_owner_id_users", "tasks", "users", ["owner_id"], ["id"], ondelete="RESTRICT"
    )
    # NOT VALID preserva linhas existentes e exige proprietario em INSERT e UPDATE.
    op.create_check_constraint(
        "ck_tasks_owner_required", "tasks", "owner_id IS NOT NULL", postgresql_not_valid=True
    )
    op.create_index(
        "ix_tasks_owner_created_id",
        "tasks",
        ["owner_id", sa.text("created_at DESC"), sa.text("id DESC")],
    )


def downgrade() -> None:
    op.drop_index("ix_tasks_owner_created_id", table_name="tasks")
    op.drop_constraint("ck_tasks_owner_required", "tasks", type_="check")
    op.drop_constraint("fk_tasks_owner_id_users", "tasks", type_="foreignkey")
    op.drop_column("tasks", "owner_id")
    op.drop_table("users")
