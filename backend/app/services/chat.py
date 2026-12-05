"""Read only explicitly selected Google Chat conversations for the authenticated owner."""

import re
from datetime import UTC, datetime, timedelta
from time import monotonic
from uuid import uuid5

import httpx2
from fastapi import HTTPException
from sqlalchemy import delete, func, select
from sqlalchemy.dialects.postgresql import insert

from app.models.connectors import ChatSelection, ConnectorGrant
from app.models.user import User
from app.models.workspace import MessageTask
from app.schemas.workspace import WorkspaceMessage
from app.services import connectors
from app.services import connectors_google as google

CHAT = "https://chat.googleapis.com/v1"
SPACE_NAME = re.compile(r"spaces/[A-Za-z0-9_-]{1,128}")
MAX_SELECTIONS = 5


def space_label(space):
    return (space.get("displayName") or f"Conversa {space['name'].split('/')[-1]}")[:200]


def require_grant(db, user, settings):
    if settings.demo_enabled:
        raise HTTPException(404, "Seleção disponível apenas com uma conta Google.")
    grant = db.get(ConnectorGrant, (user.id, "chat"))
    if grant is None:
        raise HTTPException(409, "Conecte o Google Chat para selecionar conversas.")
    return grant


def choices(db, user, settings, page_token):
    grant = require_grant(db, user, settings)
    selected = set(
        db.scalars(select(ChatSelection.space_name).where(ChatSelection.owner_id == user.id))
    )
    params = {"pageSize": 25}
    if page_token:
        params["pageToken"] = page_token
    with httpx2.Client(follow_redirects=False) as client:
        token = connectors.access_token(db, client, connectors.ConnectorConfig(), grant)
        deadline = monotonic() + 8
        payload = google.read(client, f"{CHAT}/spaces", token, deadline, params)
        spaces = {
            s["name"]: s
            for s in payload.get("spaces", [])[:25]
            if SPACE_NAME.fullmatch(s.get("name", ""))
        }
        # Keep selections on other pages visible and removable even after membership is lost.
        for name in sorted(selected - spaces.keys()):
            try:
                spaces[name] = google.read(client, f"{CHAT}/{name}", token, deadline)
            except google.ProviderError:
                spaces[name] = {"name": name, "displayName": "Conversa selecionada indisponível"}
    return {
        "items": [
            {"name": name, "label": space_label(space), "selected": name in selected}
            for name, space in spaces.items()
        ],
        "next_page_token": payload.get("nextPageToken"),
        "limit": MAX_SELECTIONS,
    }


def select_space(db, user, settings, space_id, enabled):
    name = f"spaces/{space_id}"
    if not SPACE_NAME.fullmatch(name):
        raise HTTPException(422, "Conversa inválida.")
    grant = require_grant(db, user, settings)
    if enabled:
        with httpx2.Client(follow_redirects=False) as client:
            token = connectors.access_token(db, client, connectors.ConnectorConfig(), grant)
            space = google.read(client, f"{CHAT}/{name}", token, monotonic() + 4)
            if space.get("name") != name:
                raise HTTPException(404, "Conversa indisponível.")
    # Serialize selection and disconnect. Remote reads never hold the owner's lock.
    db.scalar(select(User.id).where(User.id == user.id).with_for_update())
    current = db.scalar(
        select(ConnectorGrant.owner_id)
        .where(ConnectorGrant.owner_id == user.id, ConnectorGrant.provider == "chat")
        .with_for_update()
    )
    if current is None:
        raise HTTPException(409, "Google Chat foi desconectado.")
    if enabled:
        count = db.scalar(
            select(func.count()).select_from(ChatSelection).where(ChatSelection.owner_id == user.id)
        )
        if count >= MAX_SELECTIONS and db.get(ChatSelection, (user.id, name)) is None:
            raise HTTPException(422, "Selecione no máximo cinco conversas.")
        db.execute(
            insert(ChatSelection).values(owner_id=user.id, space_name=name).on_conflict_do_nothing()
        )
    else:
        db.execute(
            delete(ChatSelection).where(
                ChatSelection.owner_id == user.id, ChatSelection.space_name == name
            )
        )
        db.execute(
            delete(MessageTask).where(
                MessageTask.owner_id == user.id, MessageTask.chat_space == name
            )
        )


def selected_messages(db, client, token, owner, deadline):
    names = list(
        db.scalars(
            select(ChatSelection.space_name)
            .where(ChatSelection.owner_id == owner)
            .order_by(ChatSelection.space_name)
            .limit(MAX_SELECTIONS)
        )
    )
    messages = []
    failures = 0
    since = (datetime.now(UTC) - timedelta(days=7)).isoformat()
    for name in names:
        try:
            payload = google.read(
                client,
                f"{CHAT}/{name}/messages",
                token,
                deadline,
                {
                    "pageSize": 5,
                    "orderBy": "createTime DESC",
                    "filter": f'createTime > "{since}"',
                    "showDeleted": "false",
                },
            )
            for message in payload.get("messages", [])[:5]:
                identifier = message.get("name", "")
                if not re.fullmatch(
                    re.escape(name) + r"/messages/[A-Za-z0-9_.-]{1,160}", identifier
                ):
                    continue
                text = message.get("text") or "Mensagem sem texto"
                sender = message.get("sender", {})
                item = WorkspaceMessage(
                    id=uuid5(owner, "chat:" + identifier),
                    source="chat",
                    chat_space=name,
                    subject=text[:240],
                    sender=(sender.get("displayName") or "Participante do Chat")[:254],
                    received_at=message["createTime"],
                )
                messages.append(item.model_dump(mode="json"))
        except (google.ProviderError, ValueError, TypeError, KeyError, AttributeError):
            failures += 1
    if names and failures == len(names):
        raise google.ProviderError()
    detail = (
        f"{len(names)} conversa(s) selecionada(s). "
        "Até cinco mensagens por conversa dos últimos sete dias."
    )
    if failures:
        detail += f" {failures} conversa(s) indisponível(is) nesta consulta."
    if not names:
        detail = "Conectado. Selecione as conversas que deseja incluir no Athenas."
    return sorted(messages, key=lambda m: m["received_at"], reverse=True), detail
