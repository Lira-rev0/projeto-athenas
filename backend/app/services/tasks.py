from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.task import Task, TaskPriority, TaskStatus
from app.schemas.task import TaskCreate, TaskUpdate


def create_task(session: Session, owner_id: UUID, data: TaskCreate) -> Task:
    task = Task(owner_id=owner_id, **data.model_dump())
    session.add(task)
    session.flush()
    session.refresh(task)
    return task


def list_tasks(
    session: Session,
    owner_id: UUID,
    status: TaskStatus | None = None,
    priority: TaskPriority | None = None,
    *,
    page: int = 1,
    page_size: int = 10,
) -> tuple[list[Task], int]:
    statement = select(Task).where(Task.owner_id == owner_id)
    if status is not None:
        statement = statement.where(Task.status == status)
    if priority is not None:
        statement = statement.where(Task.priority == priority)
    total = session.scalar(select(func.count()).select_from(statement.subquery())) or 0
    statement = (
        statement.order_by(Task.created_at.desc(), Task.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    return list(session.scalars(statement)), total


def count_by_status(session: Session, owner_id: UUID) -> dict[TaskStatus, int]:
    counts = dict.fromkeys(TaskStatus, 0)
    rows = session.execute(
        select(Task.status, func.count()).where(Task.owner_id == owner_id).group_by(Task.status)
    )
    for task_status, count in rows:
        counts[task_status] = count
    return counts


def get_task(
    session: Session, owner_id: UUID, task_id: UUID, *, for_update: bool = False
) -> Task | None:
    statement = select(Task).where(Task.id == task_id, Task.owner_id == owner_id)
    if for_update:
        statement = statement.with_for_update()
    return session.scalar(statement)


def update_task(session: Session, owner_id: UUID, task_id: UUID, data: TaskUpdate) -> Task | None:
    task = get_task(session, owner_id, task_id, for_update=True)
    if task is None:
        return None
    changes = data.model_dump(exclude_unset=True)
    if changes:
        for field, value in changes.items():
            setattr(task, field, value)
        task.updated_at = func.now()
        session.flush()
        session.refresh(task)
    return task


def delete_task(session: Session, owner_id: UUID, task_id: UUID) -> bool:
    task = get_task(session, owner_id, task_id, for_update=True)
    if task is None:
        return False
    session.delete(task)
    session.flush()
    return True
