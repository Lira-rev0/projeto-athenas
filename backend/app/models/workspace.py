from datetime import datetime
from uuid import UUID

from sqlalchemy import DateTime, ForeignKey, ForeignKeyConstraint, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class DemoVisitor(Base):
    __tablename__ = "demo_visitors"

    owner_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)


class MessageTask(Base):
    __tablename__ = "message_tasks"
    __table_args__ = (
        ForeignKeyConstraint(
            ["owner_id", "task_id"],
            ["tasks.owner_id", "tasks.id"],
            name="fk_message_tasks_owned_task",
            ondelete="CASCADE",
        ),
    )

    owner_id: Mapped[UUID] = mapped_column(primary_key=True)
    message_id: Mapped[UUID] = mapped_column(primary_key=True)
    task_id: Mapped[UUID] = mapped_column(primary_key=True)
    source: Mapped[str] = mapped_column(String(12), default="gmail", server_default="gmail")
    chat_space: Mapped[str | None] = mapped_column(String(160))
