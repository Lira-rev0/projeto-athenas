import re
from base64 import urlsafe_b64encode
from datetime import timedelta
from hashlib import sha256
from secrets import token_urlsafe
from uuid import UUID

from sqlalchemy import delete, func, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.models.auth import AuthSession, OAuthAttempt
from app.models.user import User
from app.services.google_oidc import GoogleIdentity

ATTEMPT_MAX_AGE = 5 * 60


def new_secret() -> str:
    return token_urlsafe(32)


def secret_hash(secret: str | None) -> str | None:
    if secret is None or re.fullmatch(r"[A-Za-z0-9_-]{43}", secret) is None:
        return None
    return sha256(secret.encode("ascii")).hexdigest()


def _base64_sha256(value: str) -> str:
    return urlsafe_b64encode(sha256(value.encode("ascii")).digest()).decode("ascii").rstrip("=")


def attempt_parameters(state: str, browser_secret: str) -> tuple[str, str, str]:
    # Derive two independent values from the browser secret and state. The database
    # keeps hashes only, so a read of the attempt table reveals neither value.
    verifier = _base64_sha256(f"pkce:{browser_secret}:{state}")
    nonce = _base64_sha256(f"nonce:{browser_secret}:{state}")
    return verifier, nonce, _base64_sha256(verifier)


def save_attempt(session: Session, state: str, browser_secret: str) -> None:
    session.execute(delete(OAuthAttempt).where(OAuthAttempt.expires_at <= func.now()))
    session.add(
        OAuthAttempt(
            state_hash=secret_hash(state),
            browser_hash=secret_hash(browser_secret),
            expires_at=func.now() + timedelta(seconds=ATTEMPT_MAX_AGE),
        )
    )


def consume_attempt(session: Session, state: str, browser_secret: str) -> bool:
    state_hash = secret_hash(state)
    browser_hash = secret_hash(browser_secret)
    if state_hash is None or browser_hash is None:
        return False
    consumed = session.scalar(
        delete(OAuthAttempt)
        .where(
            OAuthAttempt.state_hash == state_hash,
            OAuthAttempt.browser_hash == browser_hash,
            OAuthAttempt.expires_at > func.now(),
        )
        .returning(OAuthAttempt.state_hash)
    )
    # Complete the atomic claim before the network exchange. A failed token
    # exchange cannot restore the attempt, and concurrent callbacks cannot use it.
    session.commit()
    return consumed is not None


def upsert_google_user(session: Session, identity: GoogleIdentity) -> User:
    statement = insert(User).values(
        google_sub=identity.sub, email=identity.email, display_name=identity.display_name
    )
    return session.scalars(
        statement.on_conflict_do_update(
            index_elements=[User.google_sub],
            set_={
                "email": statement.excluded.email,
                "display_name": statement.excluded.display_name,
                "updated_at": func.now(),
            },
        ).returning(User),
        execution_options={"populate_existing": True},
    ).one()


def create_session(
    session: Session, user_id: UUID, max_age: int, *, prune_expired: bool = True
) -> str:
    token = new_secret()
    if prune_expired:
        session.execute(delete(AuthSession).where(AuthSession.expires_at <= func.now()))
    session.add(
        AuthSession(
            token_hash=secret_hash(token),
            user_id=user_id,
            expires_at=func.now() + timedelta(seconds=max_age),
        )
    )
    return token


def session_user(session: Session, token_hash: str) -> User | None:
    return session.scalar(
        select(User)
        .join(AuthSession, AuthSession.user_id == User.id)
        .where(
            AuthSession.token_hash == token_hash,
            AuthSession.revoked_at.is_(None),
            AuthSession.expires_at > func.now(),
        )
    )


def revoke_session(session: Session, token: str | None) -> None:
    token_hash = secret_hash(token)
    if token_hash is not None:
        session.execute(
            update(AuthSession)
            .where(AuthSession.token_hash == token_hash, AuthSession.revoked_at.is_(None))
            .values(revoked_at=func.now())
        )
