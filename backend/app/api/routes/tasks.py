from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app.api.auth import CurrentUser
from app.db.session import get_session
from app.models.task import Task, TaskPriority, TaskStatus
from app.schemas.task import TaskCreate, TaskPage, TaskRead, TaskUpdate
from app.services import tasks

router = APIRouter(
    prefix="/tasks",
    tags=["tasks"],
    responses={
        401: {"description": "Autenticacao obrigatoria"},
        503: {"description": "Banco de dados indisponivel"},
    },
)
TaskSession = Annotated[Session, Depends(get_session, scope="function")]


def _task_not_found() -> HTTPException:
    return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")


def _read_task_or_404(task: Task | None) -> TaskRead:
    if task is None:
        raise _task_not_found()
    return TaskRead.model_validate(task)


@router.post("", response_model=TaskRead, status_code=status.HTTP_201_CREATED)
def create_task(data: TaskCreate, user: CurrentUser, session: TaskSession) -> TaskRead:
    return TaskRead.model_validate(tasks.create_task(session, user.id, data))


@router.get("", response_model=TaskPage)
def list_tasks(
    user: CurrentUser,
    session: TaskSession,
    status: TaskStatus | None = None,
    priority: TaskPriority | None = None,
    page: Annotated[int, Query(ge=1, le=2_147_483_647)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 10,
) -> TaskPage:
    items, total = tasks.list_tasks(
        session, user.id, status, priority, page=page, page_size=page_size
    )
    return TaskPage(
        items=[TaskRead.model_validate(task) for task in items],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/summary")
def task_summary(user: CurrentUser, session: TaskSession) -> dict[TaskStatus, int]:
    return tasks.count_by_status(session, user.id)


@router.get(
    "/{task_id}", response_model=TaskRead, responses={404: {"description": "Tarefa ausente"}}
)
def get_task(task_id: UUID, user: CurrentUser, session: TaskSession) -> TaskRead:
    return _read_task_or_404(tasks.get_task(session, user.id, task_id))


@router.patch(
    "/{task_id}", response_model=TaskRead, responses={404: {"description": "Tarefa ausente"}}
)
def update_task(
    task_id: UUID, data: TaskUpdate, user: CurrentUser, session: TaskSession
) -> TaskRead:
    """Preserva campos omitidos. Um objeto vazio nao modifica updated_at."""
    return _read_task_or_404(tasks.update_task(session, user.id, task_id, data))


@router.delete(
    "/{task_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={404: {"description": "Tarefa ausente"}},
)
def delete_task(task_id: UUID, user: CurrentUser, session: TaskSession) -> Response:
    if not tasks.delete_task(session, user.id, task_id):
        raise _task_not_found()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
