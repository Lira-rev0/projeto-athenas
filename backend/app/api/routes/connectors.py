from typing import Annotated, Literal

import httpx2
from fastapi import APIRouter, HTTPException, Query, Request, Response
from fastapi.responses import RedirectResponse

from app.api.auth import AuthDB, AuthSettings, CurrentUser, cookie_name
from app.services import auth, chat, connectors
from app.services.connectors_google import ProviderError

router = APIRouter(prefix="/integrations", tags=["integrations"])
Provider = Literal["calendar", "gmail", "chat"]


def redirect(location: str) -> RedirectResponse:
    return RedirectResponse(
        location,
        status_code=303,
        headers={"Referrer-Policy": "no-referrer", "Cache-Control": "no-store"},
    )


def result(value: str) -> RedirectResponse:
    return redirect(f"/integracoes?resultado={value}")


@router.post("/{provider}/connect", response_class=RedirectResponse)
def connect(
    provider: Provider, request: Request, settings: AuthSettings, db: AuthDB, user: CurrentUser
):
    if settings.demo_enabled or user.google_sub is None:
        return result("indisponivel")
    config = connectors.ConnectorConfig()
    if not config.ready:
        return result("indisponivel")
    browser_token = request.cookies[cookie_name("session", settings)]
    return redirect(connectors.start(db, user, settings, config, provider, browser_token))


@router.get("/{provider}/callback", response_class=RedirectResponse)
def callback(
    provider: Provider, request: Request, settings: AuthSettings, db: AuthDB, user: CurrentUser
):
    if settings.demo_enabled or user.google_sub is None:
        return result("indisponivel")
    config = connectors.ConnectorConfig()
    if not config.ready:
        return result("indisponivel")
    states = request.query_params.getlist("state")
    browser_token = request.cookies[cookie_name("session", settings)]
    if len(states) != 1 or not connectors.consume(db, user.id, provider, states[0], browser_token):
        return result("tentativa")
    codes, errors = request.query_params.getlist("code"), request.query_params.getlist("error")
    if errors == ["access_denied"] and not codes:
        return result("cancelado")
    if errors or len(codes) != 1 or not 1 <= len(codes[0]) <= 4096:
        return result("tentativa")
    verifier, _, _ = auth.attempt_parameters(states[0], browser_token)
    try:
        with httpx2.Client(follow_redirects=False) as client:
            connectors.complete(db, client, config, settings, user, provider, codes[0], verifier)
    except ProviderError as error:
        return result("permissao" if error.reason == "permissao" else "indisponivel")
    return result("conectado")


@router.post("/{provider}/disconnect", response_class=RedirectResponse)
def disconnect(provider: Provider, settings: AuthSettings, db: AuthDB, user: CurrentUser):
    if settings.demo_enabled or user.google_sub is None:
        return result("indisponivel")
    with httpx2.Client(follow_redirects=False) as client:
        revoked = connectors.disconnect(db, client, connectors.ConnectorConfig(), user, provider)
    return result("desconectado" if revoked else "revogacao-pendente")


@router.get("/chat/spaces")
def list_chat_spaces(
    settings: AuthSettings,
    db: AuthDB,
    user: CurrentUser,
    page_token: Annotated[str, Query(max_length=2048)] = "",
):
    try:
        return chat.choices(db, user, settings, page_token)
    except ProviderError:
        raise HTTPException(
            503, "Não foi possível listar as conversas. Confira as permissões do Google Chat."
        ) from None


@router.put("/chat/spaces/{space_id}", status_code=204)
def include_chat_space(space_id: str, settings: AuthSettings, db: AuthDB, user: CurrentUser):
    try:
        chat.select_space(db, user, settings, space_id, True)
    except ProviderError:
        raise HTTPException(503, "Não foi possível acessar essa conversa.") from None
    return Response(status_code=204)


@router.delete("/chat/spaces/{space_id}", status_code=204)
def exclude_chat_space(space_id: str, settings: AuthSettings, db: AuthDB, user: CurrentUser):
    chat.select_space(db, user, settings, space_id, False)
    return Response(status_code=204)
