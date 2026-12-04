from typing import Annotated

from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.db.session import get_session
from app.models.user import User
from app.services.auth import secret_hash, session_user
from app.services.demo import active_visitor

AuthDB = Annotated[Session, Depends(get_session, scope="function")]


def get_settings(request: Request) -> Settings:
    return request.app.state.settings


AuthSettings = Annotated[Settings, Depends(get_settings)]


def cookie_name(kind: str, settings: Settings) -> str:
    prefix = "__Host-" if settings.secure_cookies else ""
    namespace = "athenas_demo" if settings.demo_enabled else "athenas"
    return f"{prefix}{namespace}_{kind}"


def require_web_origin(request: Request, settings: AuthSettings) -> None:
    if request.headers.getlist("origin") != [settings.web_origin]:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Untrusted origin")


def _authentication_required() -> HTTPException:
    return HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required")


def get_session_hash(request: Request, settings: AuthSettings) -> str:
    token_hash = secret_hash(request.cookies.get(cookie_name("session", settings)))
    if token_hash is None:
        raise _authentication_required()
    return token_hash


def get_current_user(
    request: Request,
    settings: AuthSettings,
    token_hash: Annotated[str, Depends(get_session_hash)],
    session: AuthDB,
) -> User:
    user = session_user(session, token_hash)
    # Um cookie da demo só é aceito na instalação de demonstração.
    if user is None or settings.demo_enabled != (user.google_sub is None):
        raise _authentication_required()
    if settings.demo_enabled and not active_visitor(session, user.id):
        raise _authentication_required()
    if request.method not in {"GET", "HEAD", "OPTIONS"}:
        require_web_origin(request, settings)
    return user


CurrentUser = Annotated[User, Depends(get_current_user, scope="function")]
