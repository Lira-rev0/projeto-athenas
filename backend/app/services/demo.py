from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4, uuid5
from zoneinfo import ZoneInfo

from fastapi import HTTPException
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.models.task import Task, TaskPriority, TaskStatus
from app.models.user import User
from app.models.workspace import DemoVisitor, MessageTask
from app.schemas.workspace import CalendarEvent, Source, SourceItems, WorkspaceMessage
from app.services.auth import create_session

MAX_VISITORS = 200
DEMO_ZONE = "America/Sao_Paulo"


def active_visitor(session: Session, user_id: UUID) -> bool:
    return (
        session.scalar(
            select(DemoVisitor.owner_id).where(
                DemoVisitor.owner_id == user_id, DemoVisitor.expires_at > func.now()
            )
        )
        is not None
    )


def _remove_visitors(session: Session, owners: list[UUID]) -> None:
    if owners:
        # Os únicos IDs elegíveis vêm da tabela de visitantes, nunca do cliente.
        markers = select(DemoVisitor.owner_id).where(DemoVisitor.owner_id.in_(owners))
        session.execute(
            delete(Task).where(Task.owner_id.in_(markers)),
            execution_options={"synchronize_session": False},
        )
        session.execute(
            delete(User).where(User.id.in_(markers)),
            execution_options={"synchronize_session": False},
        )


def cleanup_expired(session: Session) -> None:
    expired = session.scalars(
        select(DemoVisitor.owner_id)
        .where(DemoVisitor.expires_at <= func.now())
        .limit(MAX_VISITORS)
        .with_for_update(skip_locked=True)
    )
    _remove_visitors(session, list(expired))


def remove_visitor(session: Session, user_id: UUID) -> None:
    _remove_visitors(session, [user_id])


def create_visitor(session: Session, max_age: int) -> str:
    # Serializa apenas a admissão de visitantes para respeitar o teto mesmo sob concorrência.
    session.execute(select(func.pg_advisory_xact_lock(748329140)))
    cleanup_expired(session)
    if (session.scalar(select(func.count()).select_from(DemoVisitor)) or 0) >= MAX_VISITORS:
        raise HTTPException(429, "A demonstração está cheia. Tente novamente mais tarde.")
    owner_id = uuid4()
    now = datetime.now(UTC)
    session.add(
        User(id=owner_id, email="visitante@example.test", display_name="Visitante", created_at=now)
    )
    session.flush()
    session.add(DemoVisitor(owner_id=owner_id, expires_at=now + timedelta(seconds=max_age)))
    for key, title, status, priority, days in (
        (
            "review",
            "Revisar proposta do projeto Aurora",
            TaskStatus.EM_ANDAMENTO,
            TaskPriority.URGENTE,
            -1,
        ),
        (
            "agenda",
            "Preparar pauta da revisão de design",
            TaskStatus.PENDENTE,
            TaskPriority.ALTA,
            1,
        ),
        (
            "planning",
            "Consolidar as entregas da semana",
            TaskStatus.PENDENTE,
            TaskPriority.MEDIA,
            3,
        ),
        ("notes", "Publicar notas da última reunião", TaskStatus.CONCLUIDA, TaskPriority.BAIXA, -2),
    ):
        session.add(
            Task(
                id=uuid5(owner_id, key),
                owner_id=owner_id,
                title=title,
                status=status,
                priority=priority,
                due_at=now + timedelta(days=days),
            )
        )
    session.flush()
    session.add(
        MessageTask(
            owner_id=owner_id,
            message_id=uuid5(owner_id, "design-chat"),
            task_id=uuid5(owner_id, "agenda"),
            source="chat",
        )
    )
    return create_session(session, owner_id, max_age, prune_expired=False)


def fixture_sources(user: User) -> SourceItems:
    start = user.created_at.astimezone(ZoneInfo(DEMO_ZONE)).replace(microsecond=0)
    # Cada visita mantém o mesmo calendário ao recarregar ou associar uma mensagem.
    review = start + timedelta(hours=1)
    plan = (start + timedelta(days=1)).replace(hour=10, minute=0, second=0)
    day = (start + timedelta(days=2)).date()
    events = [
        CalendarEvent(
            id=str(uuid5(user.id, key)), title=title, start=when, end=finish, all_day=all_day
        )
        for key, title, when, finish, all_day in (
            (
                "meeting",
                "Revisão de design · Projeto Aurora",
                review,
                review + timedelta(minutes=45),
                False,
            ),
            ("planning-event", "Planejamento de entregas", plan, plan + timedelta(hours=1), False),
            ("milestone", "Entrega do protótipo", day, day + timedelta(days=1), True),
        )
    ]
    messages = [
        WorkspaceMessage(
            id=uuid5(user.id, key),
            source=source,
            sender=sender,
            subject=subject,
            received_at=start - timedelta(minutes=minutes),
        )
        for key, source, sender, subject, minutes in (
            ("proposal", "gmail", "Marina Silva", "Comentários sobre a proposta Aurora", 20),
            (
                "design-chat",
                "chat",
                "Equipe Aurora",
                "Quais pontos entram na revisão de design?",
                55,
            ),
            ("deadline", "gmail", "Daniel Costa", "Datas da próxima entrega", 90),
        )
    ]
    now = datetime.now(UTC)
    return SourceItems(
        events=[e for e in events if e.all_day or e.end > now],
        messages=messages,
        integrations=[
            Source(id=source, status="demo", detail=detail)
            for source, detail in (
                ("calendar", "Agenda fictícia desta visita."),
                ("gmail", "Metadados de mensagens fictícias."),
                ("chat", "Conversas fictícias da equipe Aurora."),
                ("openai", "Respostas calculadas por regras sobre os dados da demonstração."),
            )
        ],
    )
