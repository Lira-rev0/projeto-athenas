import os
from urllib.parse import parse_qs, urlsplit
from uuid import uuid4

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient
from integration_db import get_migration, migration_connection
from sqlalchemy import delete, func, select, update
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.db.session import get_engine
from app.main import create_app
from app.models.connectors import ChatSelection, ConnectorAttempt, ConnectorGrant
from app.models.user import User
from app.models.workspace import MessageTask
from app.services import auth, chat, connectors
from app.services import connectors_google as google

pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(
        os.getenv("ATHENAS_RUN_INTEGRATION") != "1", reason="Requer PostgreSQL real"
    ),
]

ORIGIN = "http://localhost:3500"
HEADERS = {"Origin": ORIGIN}


@pytest.fixture
def connected(task_engine, monkeypatch):
    with migration_connection(task_engine):
        for revision in (
            "0004_auth_sessions",
            "0005_workspace",
            "0006_connectors",
            "0007_chat_selection",
        ):
            get_migration(revision).upgrade()
    with Session(task_engine) as db, db.begin():
        users = [
            User(id=uuid4(), email=f"u{i}@example.test", google_sub=f"subject-{i}")
            for i in range(2)
        ]
        db.add_all(users)
        db.flush()
        tokens = [auth.create_session(db, user.id, 300) for user in users]
        ids = [user.id for user in users]
    monkeypatch.setenv("GOOGLE_CONNECTOR_CLIENT_ID", "client-test")
    monkeypatch.setenv("GOOGLE_CONNECTOR_CLIENT_SECRET", "fake-secret")
    monkeypatch.setenv("CONNECTOR_TOKEN_KEY", Fernet.generate_key().decode())
    app = create_app(Settings(_env_file=None, web_origin=ORIGIN, postgres_password="fictional"))
    app.dependency_overrides[get_engine] = lambda: task_engine
    with TestClient(app, base_url=ORIGIN, follow_redirects=False) as client:
        client.cookies.set("athenas_session", tokens[0])
        yield client, tokens, ids, task_engine


def begin(client, provider="gmail"):
    response = client.post(f"/integrations/{provider}/connect", headers=HEADERS)
    assert response.status_code == 303
    url = urlsplit(response.headers["location"])
    assert url.netloc == "accounts.google.com"
    args = parse_qs(url.query)
    assert args["code_challenge_method"] == ["S256"] and len(args["code_challenge"][0]) == 43
    assert args["scope"] == ["openid " + google.SCOPES[provider]]
    assert args["redirect_uri"] == [ORIGIN + f"/integrations/{provider}/callback"]
    return args


def finish(client, state, provider="gmail"):
    return client.get(
        f"/integrations/{provider}/callback", params={"state": state, "code": "fictional"}
    ).headers["location"]


def test_owner_state_scope_expiry_and_failed_consent(connected, monkeypatch):
    client, tokens, _, engine = connected
    assert client.post("/integrations/gmail/connect").status_code == 403
    state = begin(client)["state"][0]
    client.cookies.set("athenas_session", tokens[1])
    assert finish(client, state).endswith("tentativa")
    client.cookies.set("athenas_session", tokens[0])
    assert finish(client, state, provider="calendar").endswith("tentativa")
    with Session(engine) as db, db.begin():
        db.execute(update(ConnectorAttempt).values(expires_at=func.now()))
    assert finish(client, state).endswith("tentativa")
    state = begin(client)["state"][0]
    monkeypatch.setattr(
        google, "token_exchange", lambda *args: {"scope": google.SCOPES["calendar"]}
    )
    assert finish(client, state).endswith("permissao")
    assert finish(client, state).endswith("tentativa")
    state = begin(client)["state"][0]
    monkeypatch.setattr(
        google,
        "token_exchange",
        lambda *args: {"scope": google.SCOPES["gmail"], "access_token": "fictional"},
    )
    monkeypatch.setattr(google, "read", lambda *args: {"sub": "subject-1"})
    assert finish(client, state).endswith("permissao")
    with Session(engine) as db:
        assert not db.scalars(select(ConnectorGrant)).all()


def test_message_link_checks_grant_after_remote_read(connected, monkeypatch):
    client, _, owners, engine = connected
    task = client.post("/tasks", headers=HEADERS, json={"title": "Vínculo de teste"}).json()
    message_id = str(uuid4())
    with Session(engine) as db, db.begin():
        grant = ConnectorGrant(owner_id=owners[0], provider="gmail")
        connectors.store_grant(
            connectors.ConnectorConfig(),
            grant,
            {"access_token": "fixture", "expires_in": 3600, "token_type": "Bearer"},
            None,
        )
        db.add(grant)

    def messages(*_):
        return [
            {
                "id": message_id,
                "source": "gmail",
                "subject": "Assunto fictício",
                "sender": "Teste",
                "received_at": "2026-12-03T12:00:00Z",
            }
        ]

    path = f"/workspace/messages/{message_id}/tasks/{task['id']}"
    monkeypatch.setattr(google, "gmail_messages", messages)
    assert client.put(path, headers=HEADERS).status_code == 204
    assert client.delete(path, headers=HEADERS).status_code == 204

    def revoked_while_reading(*_):
        with Session(engine) as db, db.begin():
            db.execute(delete(ConnectorGrant).where(ConnectorGrant.owner_id == owners[0]))
        return messages()

    monkeypatch.setattr(google, "gmail_messages", revoked_while_reading)
    assert client.put(path, headers=HEADERS).status_code == 404
    with Session(engine) as db:
        assert not db.scalars(select(MessageTask)).all()


def test_scope_lifecycle_disconnect_and_partial_failure(connected, monkeypatch):
    client, tokens, ids, engine = connected
    monkeypatch.setattr(google, "read", lambda *args: {"sub": "subject-0"})
    for provider in ("gmail", "calendar"):
        args = begin(client, provider)
        state = args["state"][0]

        def exchange(client, data, state=state, provider=provider):
            assert data["code_verifier"] == auth.attempt_parameters(state, tokens[0])[0]
            return {
                "access_token": "fictional-access",
                "refresh_token": "fictional-refresh",
                "expires_in": 3600,
                "token_type": "Bearer",
                "scope": google.SCOPES[provider],
            }

        monkeypatch.setattr(google, "token_exchange", exchange)
        assert finish(client, state, provider).endswith("conectado")
        assert finish(client, state, provider).endswith("tentativa")

    def failed(*_):
        raise google.ProviderError("limite")

    monkeypatch.setattr(google, "calendar_events", failed)
    monkeypatch.setattr(google, "gmail_messages", lambda *args: [])
    with Session(engine) as db:
        config = Settings(_env_file=None, postgres_password="fictional")
        sources = connectors.workspace_sources(db, db.get(User, ids[0]), config)
        statuses = {source["id"]: source for source in sources["integrations"]}
        assert statuses["gmail"]["status"] == "connected"
        assert (
            statuses["calendar"]["status"] == "unavailable"
            and statuses["calendar"]["can_disconnect"]
        )
        foreign = connectors.workspace_sources(db, db.get(User, ids[1]), config)
        assert foreign["integrations"][0]["status"] == "disconnected"
        assert len(db.scalars(select(ConnectorGrant)).all()) == 2
    monkeypatch.setattr(google, "revoke", lambda *args: True)
    client.cookies.set("athenas_session", tokens[1])
    assert (
        client.post("/integrations/gmail/disconnect", headers=HEADERS)
        .headers["location"]
        .endswith("desconectado")
    )
    with Session(engine) as db:
        assert len(db.scalars(select(ConnectorGrant)).all()) == 2
    client.cookies.set("athenas_session", tokens[0])
    assert (
        client.post("/integrations/gmail/disconnect", headers=HEADERS)
        .headers["location"]
        .endswith("desconectado")
    )
    with Session(engine) as db:
        assert not db.scalars(select(ConnectorGrant)).all()


def test_chat_consent_selection_owner_limits_and_message_links(connected, monkeypatch):
    client, tokens, ids, engine = connected
    monkeypatch.setattr(google, "read", lambda *args: {"sub": "subject-0"})
    state = begin(client, "chat")["state"][0]
    tokens_reply = {
        "access_token": "fixture-chat",
        "refresh_token": "fixture-refresh",
        "expires_in": 3600,
        "token_type": "Bearer",
        "scope": "https://www.googleapis.com/auth/chat.spaces.readonly",
    }
    monkeypatch.setattr(google, "token_exchange", lambda *args: tokens_reply)
    assert finish(client, state, "chat").endswith("permissao")
    state = begin(client, "chat")["state"][0]
    tokens_reply["scope"] = google.SCOPES["chat"]
    assert finish(client, state, "chat").endswith("conectado")
    assert finish(client, state, "chat").endswith("tentativa")

    def read(client, url, token, deadline, params=None):
        if url == chat.CHAT + "/spaces":
            return {
                "spaces": [{"name": "spaces/one", "displayName": "Conversa de teste"}],
                "nextPageToken": "next",
            }
        if url.endswith("/messages"):
            return {
                "messages": [
                    {
                        "name": "spaces/one/messages/m1",
                        "text": "Contexto fictício",
                        "createTime": "2026-12-04T12:00:00Z",
                    }
                ]
            }
        return {"name": url.removeprefix(chat.CHAT + "/"), "displayName": "Conversa de teste"}

    monkeypatch.setattr(google, "read", read)
    response = client.get("/integrations/chat/spaces")
    assert response.status_code == 200 and response.json()["next_page_token"] == "next"
    assert response.json()["items"][0]["selected"] is False
    path = "/integrations/chat/spaces/one"
    assert client.put(path).status_code == 403
    assert client.put(path, headers=HEADERS).status_code == 204
    assert client.put(path, headers=HEADERS).status_code == 204
    assert client.get("/integrations/chat/spaces").json()["items"][0]["selected"] is True
    w = client.get("/workspace").json()
    assert len(w["messages"]) == 1 and w["messages"][0]["source"] == "chat"
    message = w["messages"][0]["id"]
    task = client.post("/tasks", headers=HEADERS, json={"title": "Tarefa fictícia"}).json()
    link = f"/workspace/messages/{message}/tasks/{task['id']}"
    assert client.put(link, headers=HEADERS).status_code == 204
    assert client.get("/workspace").json()["messages"][0]["task_ids"] == [task["id"]]
    client.cookies.set("athenas_session", tokens[1])
    assert client.get("/integrations/chat/spaces").status_code == 409
    assert client.delete(path, headers=HEADERS).status_code == 409
    client.cookies.set("athenas_session", tokens[0])
    for name in ("two", "three", "four", "five"):
        assert client.put(f"/integrations/chat/spaces/{name}", headers=HEADERS).status_code == 204
    assert client.put("/integrations/chat/spaces/six", headers=HEADERS).status_code == 422
    assert client.delete(path, headers=HEADERS).status_code == 204
    assert client.delete(path, headers=HEADERS).status_code == 204
    with Session(engine) as db:
        assert len(db.scalars(select(ChatSelection)).all()) == 4
        assert not db.scalars(select(MessageTask)).all()
    assert client.put(link, headers=HEADERS).status_code == 404
