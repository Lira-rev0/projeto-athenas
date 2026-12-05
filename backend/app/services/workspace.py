from datetime import UTC, datetime
from unicodedata import normalize
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import case, delete, func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.models.connectors import ChatSelection, ConnectorGrant
from app.models.task import Task, TaskPriority, TaskStatus
from app.models.user import User
from app.models.workspace import MessageTask
from app.schemas.task import TaskRead
from app.schemas.workspace import (
    AssistantAnswer,
    AssistantQuestion,
    Briefing,
    Counts,
    Reference,
    SourceItems,
    TaskLabel,
    Workspace,
)
from app.services import connectors, connectors_ai
from app.services.demo import fixture_sources
from app.services.tasks import get_task


def _sources(session: Session, user: User, settings: Settings) -> SourceItems:
    if settings.demo_enabled:
        return fixture_sources(user)
    return SourceItems.model_validate(connectors.workspace_sources(session, user, settings))


def _tasks(session: Session, owner_id: UUID) -> tuple[list[TaskRead], Counts]:
    now = datetime.now(UTC)
    active = (
        Task.owner_id == owner_id,
        Task.status.in_([TaskStatus.PENDENTE, TaskStatus.EM_ANDAMENTO]),
    )
    total, overdue = session.execute(
        select(func.count(), func.count().filter(Task.due_at < now)).where(*active)
    ).one()
    rank = case(
        {TaskPriority.URGENTE: 0, TaskPriority.ALTA: 1, TaskPriority.MEDIA: 2},
        value=Task.priority,
        else_=3,
    )
    statement = (
        select(Task)
        .where(*active)
        .order_by(
            case((Task.due_at < now, 0), else_=1),
            rank,
            Task.due_at.asc().nulls_last(),
            Task.id,
        )
        .limit(10)
    )
    return [TaskRead.model_validate(t) for t in session.scalars(statement)], Counts(
        open=total, overdue=overdue
    )


def _linked_tasks(session: Session, owner_id: UUID, items: SourceItems) -> None:
    messages = {m.id: m for m in items.messages}
    if not messages:
        return
    query = (
        select(MessageTask.message_id, Task.id, Task.title)
        .join(Task, (Task.owner_id == MessageTask.owner_id) & (Task.id == MessageTask.task_id))
        .where(MessageTask.owner_id == owner_id, MessageTask.message_id.in_(messages))
        .order_by(Task.title, Task.id)
    )
    for message_id, task_id, title in session.execute(query):
        messages[message_id].task_ids.append(task_id)
        messages[message_id].linked_tasks.append(TaskLabel(id=task_id, title=title))


def _task_ref(task: TaskRead) -> Reference:
    return Reference(kind="task", id=str(task.id), label=task.title)


def build_briefing(tasks: list[TaskRead], counts: Counts, items: SourceItems) -> Briefing:
    text = f"Tarefas em aberto: {counts.open}. Com prazo vencido: {counts.overdue}."
    refs = []
    if tasks:
        text += f" Comece por “{tasks[0].title}”."
        refs.append(_task_ref(tasks[0]))
    if items.events:
        event = items.events[0]
        text += f" Próximo compromisso: {event.title}."
        refs.append(Reference(kind="event", id=event.id, label=event.title))
    if items.messages:
        message = items.messages[0]
        text += f" Mensagem recente: {message.subject}."
        refs.append(Reference(kind="message", id=str(message.id), label=message.subject))
    names = {"calendar": "Agenda", "gmail": "Gmail", "chat": "Google Chat"}
    gaps = [
        f"{names[s.id]}: {s.detail}"
        for s in items.integrations
        if s.id in names and s.status not in {"connected", "demo"}
    ]
    return Briefing(text=text, references=refs, gaps=gaps)


def snapshot(session: Session, user: User, settings: Settings) -> Workspace:
    tasks, counts = _tasks(session, user.id)
    items = _sources(session, user, settings)
    _linked_tasks(session, user.id, items)
    return Workspace(
        demo=settings.demo_enabled,
        tasks=tasks,
        counts=counts,
        events=items.events,
        messages=items.messages,
        sources=items.integrations,
        briefing=build_briefing(tasks, counts, items),
    )


def change_link(
    session: Session, user: User, settings: Settings, message_id: UUID, task_id: UUID, *, add: bool
) -> None:
    # A remoção continua disponível mesmo que o provedor já não apresente a mensagem.
    message = None
    if add:
        message = next(
            (m for m in _sources(session, user, settings).messages if m.id == message_id), None
        )
        if message is None:
            raise HTTPException(404, "Mensagem não encontrada")
    if add and not settings.demo_enabled:
        # A desconexão pode ocorrer durante a leitura da mensagem. Preserve a limpeza
        # dos vínculos mesmo quando uma associação e uma revogação chegam juntas.
        grant = session.scalar(
            select(ConnectorGrant.owner_id)
            .where(ConnectorGrant.owner_id == user.id, ConnectorGrant.provider == message.source)
            .with_for_update(read=True)
        )
        if grant is None:
            raise HTTPException(404, "Mensagem não encontrada")
        if message.source == "chat":
            selection = session.scalar(
                select(ChatSelection.space_name)
                .where(
                    ChatSelection.owner_id == user.id,
                    ChatSelection.space_name == message.chat_space,
                )
                .with_for_update(read=True)
            )
            if selection is None:
                raise HTTPException(404, "Conversa não selecionada")
    if get_task(session, user.id, task_id, for_update=True) is None:
        raise HTTPException(404, "Tarefa não encontrada")
    if add:
        session.execute(
            insert(MessageTask)
            .values(
                owner_id=user.id,
                message_id=message_id,
                task_id=task_id,
                source=message.source,
                chat_space=message.chat_space,
            )
            .on_conflict_do_nothing()
        )
    else:
        session.execute(
            delete(MessageTask).where(
                MessageTask.owner_id == user.id,
                MessageTask.message_id == message_id,
                MessageTask.task_id == task_id,
            )
        )


def _rules(question: str, ws: Workspace) -> AssistantAnswer:
    query = normalize("NFKD", question.casefold()).encode("ascii", "ignore").decode()
    refs: list[Reference] = []
    if any(word in query for word in ("agend", "compromiss", "reuniao", "evento")):
        refs = [Reference(kind="event", id=e.id, label=e.title) for e in ws.events[:5]]
        answer = (
            f"Próximos compromissos: {', '.join(r.label for r in refs)}."
            if refs
            else "Nenhum compromisso disponível na janela de sete dias."
        )
    elif any(word in query for word in ("mensag", "email", "gmail", "chat", "vincul", "associa")):
        messages = ws.messages
        linked_only = any(word in query for word in ("vincul", "associa", "ligad", "relacionad"))
        if linked_only:
            messages = [m for m in messages if m.task_ids]
        if "gmail" in query or "chat" in query:
            messages = [m for m in messages if m.source in query]
        refs = [Reference(kind="message", id=str(m.id), label=m.subject) for m in messages[:5]]
        answer = (
            f"Mensagens correspondentes: {', '.join(r.label for r in refs)}."
            if refs
            else "Nenhuma mensagem disponível para essa consulta."
        )
        if linked_only and messages:
            pairs = []
            linked_ids = set()
            for message in messages[:5]:
                tasks = message.linked_tasks[:2]
                pairs.append(f"“{message.subject}” → {', '.join(t.title for t in tasks)}")
                for task in tasks:
                    if task.id not in linked_ids:
                        refs.append(Reference(kind="task", id=str(task.id), label=task.title))
                        linked_ids.add(task.id)
            answer = "Vínculos entre mensagens e tarefas: " + ". ".join(pairs) + "."
    elif any(
        word in query
        for word in (
            "tarefa",
            "prioriz",
            "priori",
            "atras",
            "prazo",
            "vence",
            "vencid",
            "foco",
            "focar",
        )
    ):
        tasks = ws.tasks
        if any(w in query for w in ("atras", "vencid", "venceram", "venceu")):
            tasks = [t for t in tasks if t.due_at and t.due_at < datetime.now(UTC)]
        refs = [_task_ref(t) for t in tasks[:5]]
        answer = (
            f"Tarefas em ordem de atenção: {', '.join(r.label for r in refs)}."
            if refs
            else "Nenhuma tarefa em aberto corresponde à consulta."
        )
    elif any(word in query for word in ("hoje", "dia", "resum", "briefing")):
        return AssistantAnswer(**ws.briefing.model_dump(), mode="rules")
    else:
        answer = (
            "Posso consultar tarefas prioritárias, compromissos dos próximos sete dias "
            "ou mensagens vinculadas. Qual deles você quer ver?"
        )
    return AssistantAnswer(text=answer, references=refs, gaps=ws.briefing.gaps, mode="rules")


def answer(
    session: Session, user: User, settings: Settings, query: AssistantQuestion
) -> AssistantAnswer:
    external_allowed = (
        query.use_openai and not settings.demo_enabled and user.google_sub is not None
    )
    if external_allowed:
        tasks, _ = _tasks(session, user.id)
        context = [
            t.model_dump(mode="json", include={"id", "title", "priority", "status", "due_at"})
            for t in tasks
        ]
        ids = connectors_ai.recommend(query.question, context) if context else None
        allowed = {str(t.id): t for t in tasks}
        if (
            ids
            and len(ids) <= len(allowed)
            and len(set(ids)) == len(ids)
            and all(i in allowed for i in ids)
        ):
            refs = [_task_ref(allowed[i]) for i in ids]
            return AssistantAnswer(
                mode="openai",
                text=f"Ordem sugerida para suas tarefas: {', '.join(r.label for r in refs)}.",
                references=refs,
                gaps=["A análise considera somente tarefas do Athenas."],
            )
    result = _rules(query.question, snapshot(session, user, settings))
    if external_allowed:
        result.gaps.append("A análise OpenAI não está disponível. Resposta calculada por regras.")
    return result
