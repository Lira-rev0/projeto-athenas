from datetime import date
from typing import Annotated, Literal
from uuid import UUID

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, StringConstraints

from app.schemas.task import TaskRead


class CalendarEvent(BaseModel):
    id: str
    title: str
    start: AwareDatetime | date
    end: AwareDatetime | date
    all_day: bool
    source: Literal["calendar"] = "calendar"


class TaskLabel(BaseModel):
    id: UUID
    title: str


class WorkspaceMessage(BaseModel):
    id: UUID
    source: Literal["gmail", "chat"]
    subject: str
    sender: str
    received_at: AwareDatetime
    task_ids: list[UUID] = Field(default_factory=list)
    linked_tasks: list[TaskLabel] = Field(default_factory=list)
    chat_space: str | None = None


class Source(BaseModel):
    id: Literal["calendar", "gmail", "chat", "openai"]
    status: Literal["demo", "connected", "disconnected", "unavailable", "planned"]
    detail: str
    can_connect: bool = False
    can_disconnect: bool = False


class SourceItems(BaseModel):
    events: list[CalendarEvent]
    messages: list[WorkspaceMessage]
    integrations: list[Source]


class Reference(BaseModel):
    kind: Literal["task", "event", "message"]
    id: str
    label: str


class Briefing(BaseModel):
    text: str
    references: list[Reference]
    gaps: list[str]


class Counts(BaseModel):
    open: int
    overdue: int


class Workspace(BaseModel):
    demo: bool
    tasks: list[TaskRead]
    counts: Counts
    events: list[CalendarEvent]
    messages: list[WorkspaceMessage]
    sources: list[Source]
    briefing: Briefing


class AssistantQuestion(BaseModel):
    model_config = ConfigDict(extra="forbid")

    question: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]
    use_openai: bool = False


class AssistantAnswer(Briefing):
    mode: Literal["rules", "openai"]
