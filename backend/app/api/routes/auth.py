from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, ConfigDict

from app.api.auth import AuthDB, AuthSettings, CurrentUser, cookie_name, require_web_origin
from app.services import auth, demo
from app.services.google_oidc import GoogleOIDC, InvalidGoogleIdentity

router = APIRouter(prefix="/auth", tags=["auth"])


class SessionProfile(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    email: str
    display_name: str | None
    demo: bool = False


def get_google_provider(request: Request) -> GoogleOIDC:
    return request.app.state.google_provider


GoogleProvider = Annotated[GoogleOIDC, Depends(get_google_provider)]


def _redirect(location: str) -> RedirectResponse:
    return RedirectResponse(location, status_code=303, headers={"Referrer-Policy": "no-referrer"})


def _cookie(
    response: RedirectResponse, kind: str, value: str, max_age: int, settings: AuthSettings
) -> None:
    response.set_cookie(
        cookie_name(kind, settings),
        value,
        max_age=max_age,
        httponly=True,
        secure=settings.secure_cookies,
        samesite="lax",
        path="/",
    )


@router.get("/status")
def oauth_status(settings: AuthSettings) -> dict[str, bool]:
    return {"google_configured": settings.google_configured, "demo_enabled": settings.demo_enabled}


@router.post("/demo", dependencies=[Depends(require_web_origin)], response_class=RedirectResponse)
def start_demo(request: Request, settings: AuthSettings, session: AuthDB) -> RedirectResponse:
    if not settings.demo_enabled:
        raise HTTPException(404, "Demonstração desabilitada")
    existing = auth.secret_hash(request.cookies.get(cookie_name("session", settings)))
    visitor = auth.session_user(session, existing) if existing else None
    response = _redirect("/hoje")
    if (
        visitor is not None
        and visitor.google_sub is None
        and demo.active_visitor(session, visitor.id)
    ):
        return response
    token = demo.create_visitor(session, settings.demo_session_max_age)
    _cookie(response, "session", token, settings.demo_session_max_age, settings)
    return response


@router.post("/google", dependencies=[Depends(require_web_origin)], response_class=RedirectResponse)
def start_google_login(
    settings: AuthSettings, session: AuthDB, google: GoogleProvider
) -> RedirectResponse:
    if not settings.google_configured:
        return _redirect("/login?erro=configuracao")
    state, browser_secret = auth.new_secret(), auth.new_secret()
    _, nonce, challenge = auth.attempt_parameters(state, browser_secret)
    auth.save_attempt(session, state, browser_secret)
    response = _redirect(google.authorize(state, nonce, challenge))
    _cookie(response, "oauth", browser_secret, auth.ATTEMPT_MAX_AGE, settings)
    return response


@router.get("/google/callback", response_class=RedirectResponse)
def google_callback(
    request: Request, settings: AuthSettings, session: AuthDB, google: GoogleProvider
) -> RedirectResponse:
    if not settings.google_configured:
        return _redirect("/login?erro=configuracao")

    states = request.query_params.getlist("state")
    browser_secret = request.cookies.get(cookie_name("oauth", settings))
    if (
        len(states) != 1
        or browser_secret is None
        or not auth.consume_attempt(session, states[0], browser_secret)
    ):
        return _redirect("/login?erro=tentativa")

    codes = request.query_params.getlist("code")
    errors = request.query_params.getlist("error")
    if errors == ["access_denied"] and not codes:
        response = _redirect("/login?erro=cancelado")
    elif errors or len(codes) != 1 or not 1 <= len(codes[0]) <= 4096:
        response = _redirect("/login?erro=identidade")
    else:
        verifier, nonce, _ = auth.attempt_parameters(states[0], browser_secret)
        try:
            identity = google.exchange(codes[0], verifier, nonce)
        except InvalidGoogleIdentity:
            response = _redirect("/login?erro=identidade")
        else:
            user = auth.upsert_google_user(session, identity)
            token = auth.create_session(session, user.id, settings.session_max_age)
            auth.revoke_session(session, request.cookies.get(cookie_name("session", settings)))
            response = _redirect("/")
            _cookie(response, "session", token, settings.session_max_age, settings)
    _cookie(response, "oauth", "", 0, settings)
    return response


@router.get("/session", response_model=SessionProfile)
def read_session(user: CurrentUser) -> SessionProfile:
    return SessionProfile.model_validate(user).model_copy(update={"demo": user.google_sub is None})


@router.post("/logout", dependencies=[Depends(require_web_origin)], response_class=RedirectResponse)
def logout(request: Request, settings: AuthSettings, session: AuthDB) -> RedirectResponse:
    token = request.cookies.get(cookie_name("session", settings))
    if settings.demo_enabled and (hashed := auth.secret_hash(token)):
        visitor = auth.session_user(session, hashed)
        if visitor is not None and visitor.google_sub is None:
            demo.remove_visitor(session, visitor.id)
    auth.revoke_session(session, token)
    response = _redirect("/login")
    _cookie(response, "session", "", 0, settings)
    _cookie(response, "oauth", "", 0, settings)
    return response
