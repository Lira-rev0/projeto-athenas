from uuid import UUID

from fastapi import APIRouter, Response

from app.api.auth import AuthDB, AuthSettings, CurrentUser
from app.schemas.workspace import AssistantAnswer, AssistantQuestion, Workspace
from app.services import workspace

router = APIRouter(prefix="/workspace", tags=["workspace"])


@router.get("")
def get_workspace(user: CurrentUser, session: AuthDB, settings: AuthSettings) -> Workspace:
    return workspace.snapshot(session, user, settings)


@router.put("/messages/{message_id}/tasks/{task_id}", status_code=204)
def add_task_reference(
    message_id: UUID, task_id: UUID, user: CurrentUser, session: AuthDB, settings: AuthSettings
) -> Response:
    workspace.change_link(session, user, settings, message_id, task_id, add=True)
    return Response(status_code=204)


@router.delete("/messages/{message_id}/tasks/{task_id}", status_code=204)
def remove_task_reference(
    message_id: UUID, task_id: UUID, user: CurrentUser, session: AuthDB, settings: AuthSettings
) -> Response:
    workspace.change_link(session, user, settings, message_id, task_id, add=False)
    return Response(status_code=204)


@router.post("/assistant")
def ask(
    data: AssistantQuestion, user: CurrentUser, session: AuthDB, settings: AuthSettings
) -> AssistantAnswer:
    return workspace.answer(session, user, settings, data)
