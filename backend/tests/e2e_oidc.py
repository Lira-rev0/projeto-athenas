"""Servidor usado pelo Compose E2E. A imagem da API nao inclui este modulo."""

import json
import os
from base64 import urlsafe_b64encode
from datetime import UTC, datetime, timedelta
from hashlib import sha256
from secrets import token_urlsafe
from threading import Lock
from urllib.parse import parse_qs, urlencode

import jwt
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi import HTTPException, Request, Response
from fastapi.responses import RedirectResponse
from sqlalchemy import func, update

from app.api.auth import AuthDB, AuthSettings, cookie_name
from app.api.routes.auth import get_google_provider
from app.core.config import Settings
from app.main import create_app
from app.models.auth import AuthSession
from app.services.auth import secret_hash
from app.services.google_oidc import GoogleOIDC

settings = Settings()
key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
key_id = "athenas-e2e"
codes: dict[str, tuple[str, str]] = {}
codes_lock = Lock()


class LocalGoogle(GoogleOIDC):
    authorization_url = f"http://localhost:{int(os.getenv('E2E_API_PORT', '8300'))}/_oidc/authorize"
    token_url = "http://127.0.0.1:8000/_oidc/token"
    jwks_url = "http://127.0.0.1:8000/_oidc/jwks"


provider = LocalGoogle(settings)
app = create_app(settings)
app.dependency_overrides[get_google_provider] = lambda: provider


@app.get("/_oidc/authorize")
def authorize(
    client_id: str,
    redirect_uri: str,
    response_type: str,
    scope: str,
    state: str,
    nonce: str,
    code_challenge: str,
    code_challenge_method: str,
) -> RedirectResponse:
    if (
        client_id != settings.google_client_id
        or redirect_uri != settings.google_redirect_uri
        or response_type != "code"
        or scope != "openid email profile"
        or code_challenge_method != "S256"
    ):
        raise HTTPException(400, "Invalid test authorization")
    code = token_urlsafe(32)
    with codes_lock:
        codes[code] = (code_challenge, nonce)
    return RedirectResponse(
        f"{redirect_uri}?{urlencode({'code': code, 'state': state})}", status_code=303
    )


@app.post("/_oidc/token")
async def exchange(request: Request) -> dict[str, str]:
    data = parse_qs((await request.body()).decode())
    if (
        data.get("client_id") != [settings.google_client_id]
        or data.get("client_secret") != [settings.google_client_secret.get_secret_value()]
        or data.get("redirect_uri") != [settings.google_redirect_uri]
        or data.get("grant_type") != ["authorization_code"]
    ):
        raise HTTPException(400, "Invalid test token request")
    with codes_lock:
        authorization = codes.pop(data.get("code", [""])[0], None)
    verifier = data.get("code_verifier", [""])[0]
    challenge = urlsafe_b64encode(sha256(verifier.encode()).digest()).decode().rstrip("=")
    if authorization is None or challenge != authorization[0]:
        raise HTTPException(400, "Invalid test code or verifier")
    now = datetime.now(UTC)
    token = jwt.encode(
        {
            "iss": "https://accounts.google.com",
            "aud": settings.google_client_id,
            "iat": now,
            "exp": now + timedelta(minutes=2),
            "nonce": authorization[1],
            "sub": "athenas-browser-tests",
            "email": "navegador@example.test",
            "email_verified": True,
            "name": "Pessoa de Teste",
        },
        key,
        algorithm="RS256",
        headers={"kid": key_id},
    )
    return {"id_token": token, "access_token": "unused-fictional-access-token"}


@app.get("/_oidc/jwks")
def jwks() -> dict:
    jwk = json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(key.public_key()))
    return {"keys": [{**jwk, "kid": key_id, "use": "sig", "alg": "RS256"}]}


@app.post("/_e2e/expire", status_code=204)
def expire_session(request: Request, config: AuthSettings, session: AuthDB) -> Response:
    hashed = secret_hash(request.cookies.get(cookie_name("session", config)))
    if hashed is None:
        raise HTTPException(401, "Missing test session")
    updated = session.scalar(
        update(AuthSession)
        .where(AuthSession.token_hash == hashed)
        .values(expires_at=func.now())
        .returning(AuthSession.token_hash)
    )
    if updated is None:
        raise HTTPException(404, "Unknown test session")
    return Response(status_code=204)
