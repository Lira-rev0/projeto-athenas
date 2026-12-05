"""Consent and credential lifecycle for owner-scoped, read-only workspace sources."""

import json
from datetime import UTC, datetime, timedelta
from time import monotonic
from urllib.parse import urlencode
from zoneinfo import ZoneInfo

import httpx2
from cryptography.fernet import Fernet, InvalidToken
from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.core.config import ENV_FILE, Settings
from app.models.connectors import ChatSelection, ConnectorAttempt, ConnectorGrant
from app.models.user import User
from app.models.workspace import MessageTask
from app.schemas.workspace import CalendarEvent, WorkspaceMessage
from app.services import auth
from app.services import connectors_google as google
from app.services.connectors_ai import AIConfig


class ConnectorConfig(BaseSettings):
    model_config = SettingsConfigDict(env_file=ENV_FILE, env_file_encoding="utf-8", extra="ignore")
    google_connector_client_id: str = ""
    google_connector_client_secret: SecretStr = SecretStr("")
    connector_token_key: SecretStr = SecretStr("")
    connector_timezone: str = "America/Sao_Paulo"

    def cipher(self) -> Fernet:
        try:
            return Fernet(self.connector_token_key.get_secret_value().encode("ascii"))
        except (ValueError, UnicodeError):
            raise google.ProviderError() from None

    @property
    def ready(self) -> bool:
        try:
            self.cipher()
            return bool(
                self.google_connector_client_id
                and self.google_connector_client_secret.get_secret_value()
            )
        except google.ProviderError:
            return False

    def credentials(self) -> dict:
        return {
            "client_id": self.google_connector_client_id,
            "client_secret": self.google_connector_client_secret.get_secret_value(),
        }


def redirect_uri(settings, provider):
    return f"{settings.web_origin}/integrations/{provider}/callback"


def start(session, user, settings, config, provider, browser_token):
    state = auth.new_secret()
    _, _, challenge = auth.attempt_parameters(state, browser_token)
    session.execute(delete(ConnectorAttempt).where(ConnectorAttempt.expires_at <= func.now()))
    session.add(
        ConnectorAttempt(
            state_hash=auth.secret_hash(state),
            owner_id=user.id,
            provider=provider,
            session_hash=auth.secret_hash(browser_token),
            expires_at=func.now() + timedelta(minutes=5),
        )
    )
    params = {
        "client_id": config.google_connector_client_id,
        "redirect_uri": redirect_uri(settings, provider),
        "response_type": "code",
        "scope": f"openid {google.SCOPES[provider]}",
        "state": state,
        "code_challenge_method": "S256",
        "code_challenge": challenge,
        "access_type": "offline",
        "prompt": "consent",
        "login_hint": user.google_sub,
    }
    return f"{google.AUTHORIZE}?{urlencode(params)}"


def consume(session, owner_id, provider, state, browser_token):
    state_hash = auth.secret_hash(state)
    if state_hash is None:
        return False
    # Serialize grant replacement/disconnect, including the first grant for an owner.
    session.scalar(select(User.id).where(User.id == owner_id).with_for_update())
    return (
        session.scalar(
            delete(ConnectorAttempt)
            .where(
                ConnectorAttempt.state_hash == state_hash,
                ConnectorAttempt.owner_id == owner_id,
                ConnectorAttempt.provider == provider,
                ConnectorAttempt.session_hash == auth.secret_hash(browser_token),
                ConnectorAttempt.expires_at > func.now(),
            )
            .returning(ConnectorAttempt.state_hash)
        )
        is not None
    )


def unseal(config, grant):
    try:
        data = json.loads(config.cipher().decrypt(grant.ciphertext))
        if data["owner"] != str(grant.owner_id) or data["source"] != grant.provider:
            raise google.ProviderError()
        return data
    except (InvalidToken, ValueError, KeyError, TypeError):
        raise google.ProviderError() from None


def store_grant(config, grant, tokens, old_refresh):
    access = tokens.get("access_token")
    refresh = tokens.get("refresh_token") or old_refresh
    if (
        not isinstance(access, str)
        or not 0 < len(access) <= 8192
        or (refresh is not None and (not isinstance(refresh, str) or not 0 < len(refresh) <= 8192))
        or str(tokens.get("token_type", "")).lower() != "bearer"
    ):
        raise google.ProviderError("permissao")
    seconds = tokens.get("expires_in")
    if type(seconds) is not int or not 0 < seconds <= 86400:
        raise google.ProviderError()
    data = {
        "owner": str(grant.owner_id),
        "source": grant.provider,
        "access": access,
        "refresh": refresh,
        "expires": datetime.now(UTC).timestamp() + seconds,
    }
    grant.ciphertext = config.cipher().encrypt(json.dumps(data).encode())


def complete(session, client, config, settings, user, provider, code, verifier):
    tokens = google.token_exchange(
        client,
        {
            **config.credentials(),
            "grant_type": "authorization_code",
            "code": code,
            "code_verifier": verifier,
            "redirect_uri": redirect_uri(settings, provider),
        },
    )
    scope = tokens.get("scope", "")
    if not isinstance(scope, str) or not set(google.SCOPES[provider].split()).issubset(
        scope.split()
    ):
        raise google.ProviderError("permissao")
    access = tokens.get("access_token")
    if not isinstance(access, str) or not 0 < len(access) <= 8192:
        raise google.ProviderError("permissao")
    identity = google.read(client, google.USERINFO, access, monotonic() + 3)
    if identity.get("sub") != user.google_sub:
        raise google.ProviderError("permissao")
    grant = session.get(ConnectorGrant, (user.id, provider), with_for_update=True)
    old_refresh = unseal(config, grant)["refresh"] if grant is not None else None
    if grant is None:
        grant = ConnectorGrant(owner_id=user.id, provider=provider)
    store_grant(config, grant, tokens, old_refresh)
    session.add(grant)


def access_token(session, client, config, grant):
    data = unseal(config, grant)
    if data["expires"] > datetime.now(UTC).timestamp() + 30:
        return data["access"]
    # Hold a row lock only across token rotation. A slow Calendar/Gmail read must
    # not block another navigation, disconnect, or unrelated database work.
    with Session(session.get_bind()) as renew, renew.begin():
        current = renew.get(ConnectorGrant, (grant.owner_id, grant.provider), with_for_update=True)
        if current is None:
            raise google.ProviderError("permissao")
        data = unseal(config, current)
        if data["expires"] > datetime.now(UTC).timestamp() + 30:
            return data["access"]
        return refresh_token(client, config, current, data)


def refresh_token(client, config, grant, data):
    if not data["refresh"]:
        raise google.ProviderError("permissao")
    tokens = google.token_exchange(
        client,
        {
            **config.credentials(),
            "grant_type": "refresh_token",
            "refresh_token": data["refresh"],
        },
    )
    scope = tokens.get("scope")
    if scope is not None and (
        not isinstance(scope, str)
        or not set(google.SCOPES[grant.provider].split()).issubset(scope.split())
    ):
        raise google.ProviderError("permissao")
    store_grant(config, grant, tokens, data["refresh"])
    return tokens["access_token"]


def disconnect(session, client, config, user, provider):
    session.scalar(select(User.id).where(User.id == user.id).with_for_update())
    session.execute(
        delete(ConnectorAttempt).where(
            ConnectorAttempt.owner_id == user.id, ConnectorAttempt.provider == provider
        )
    )
    grant = session.get(ConnectorGrant, (user.id, provider), with_for_update=True)
    if grant is None:
        return True
    try:
        data = unseal(config, grant)
        revoked = google.revoke(client, data["refresh"] or data["access"])
    except google.ProviderError:
        revoked = False
    if revoked:
        # Google revokes every scope granted to the project, across Calendar, Gmail and Chat.
        session.execute(delete(ConnectorGrant).where(ConnectorGrant.owner_id == user.id))
        session.execute(delete(ConnectorAttempt).where(ConnectorAttempt.owner_id == user.id))
        session.execute(delete(ChatSelection).where(ChatSelection.owner_id == user.id))
    else:
        session.delete(grant)
    if revoked:
        session.execute(delete(MessageTask).where(MessageTask.owner_id == user.id))
    elif provider in {"gmail", "chat"}:
        session.execute(
            delete(MessageTask).where(
                MessageTask.owner_id == user.id, MessageTask.source == provider
            )
        )
        if provider == "chat":
            session.execute(delete(ChatSelection).where(ChatSelection.owner_id == user.id))
    return revoked


def workspace_sources(session: Session, user: User, settings: Settings) -> dict:
    result = {"events": [], "messages": [], "integrations": []}
    if settings.demo_enabled or user.google_sub is None:
        return result
    config = ConnectorConfig()
    for provider in google.SCOPES:
        grant = session.get(ConnectorGrant, (user.id, provider))
        state, detail = (
            "unavailable",
            "Configure o cliente OAuth e a chave de criptografia no servidor.",
        )
        if config.ready and grant is None:
            state, detail = "disconnected", "Autorize a leitura na sua conta Google."
        elif config.ready:
            try:
                with httpx2.Client(follow_redirects=False) as client:
                    deadline = monotonic() + 4
                    token = access_token(session, client, config, grant)
                    if provider == "calendar":
                        events = google.calendar_events(
                            client, token, user.id, ZoneInfo(config.connector_timezone), deadline
                        )
                        result["events"] = [
                            CalendarEvent.model_validate(event).model_dump(mode="json")
                            for event in events
                        ]
                        detail = "Agenda principal, próximos sete dias. Até 75 compromissos."
                    elif provider == "gmail":
                        messages = google.gmail_messages(client, token, user.id, deadline)
                        result["messages"].extend(
                            [
                                WorkspaceMessage.model_validate(msg).model_dump(mode="json")
                                for msg in messages
                            ]
                        )
                        detail = (
                            "Até cinco mensagens com estrela. Somente remetente, assunto e data."
                        )
                    else:
                        from app.services.chat import selected_messages

                        messages, detail = selected_messages(
                            session, client, token, user.id, deadline
                        )
                        result["messages"].extend(messages)
                state = "connected"
            except google.ProviderError as error:
                detail = {
                    "permissao": "O Google recusou o acesso. Autorize novamente.",
                    "limite": "Limite do Google atingido. Tente mais tarde.",
                }.get(error.reason, "Não foi possível consultar esta fonte agora.")
            except (ValueError, TypeError, AttributeError, KeyError, OSError, OverflowError):
                detail = "Formato de resposta ou fuso horário indisponível."
        result["integrations"].append(
            {
                "id": provider,
                "status": state,
                "detail": detail,
                "can_connect": config.ready and state != "connected",
                "can_disconnect": grant is not None,
            }
        )
    ready = AIConfig().ready
    result["integrations"].extend(
        [
            {
                "id": "openai",
                "status": "connected" if ready else "unavailable",
                "detail": "Adaptador configurado. Cada pergunta exige autorização."
                if ready
                else "O briefing por regras está disponível.",
            },
        ]
    )
    return result
