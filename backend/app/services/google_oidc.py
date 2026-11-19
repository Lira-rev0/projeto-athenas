import re
from dataclasses import dataclass
from secrets import compare_digest
from urllib.parse import urlencode

import httpx2
import jwt

from app.core.config import Settings


class InvalidGoogleIdentity(Exception):
    """A resposta do provedor nao prova uma identidade valida."""


@dataclass(frozen=True)
class GoogleIdentity:
    sub: str
    email: str
    display_name: str | None


class GoogleOIDC:
    authorization_url = "https://accounts.google.com/o/oauth2/v2/auth"
    token_url = "https://oauth2.googleapis.com/token"
    jwks_url = "https://www.googleapis.com/oauth2/v3/certs"
    issuers = ("https://accounts.google.com", "accounts.google.com")

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.jwks = jwt.PyJWKClient(self.jwks_url, timeout=3)

    def authorize(self, state: str, nonce: str, challenge: str) -> str:
        params = {
            "client_id": self.settings.google_client_id,
            "redirect_uri": self.settings.google_redirect_uri,
            "response_type": "code",
            "scope": "openid email profile",
            "state": state,
            "nonce": nonce,
            "code_challenge": challenge,
            "code_challenge_method": "S256",
        }
        return f"{self.authorization_url}?{urlencode(params)}"

    def exchange(self, code: str, verifier: str, nonce: str) -> GoogleIdentity:
        try:
            response = httpx2.post(
                self.token_url,
                data={
                    "grant_type": "authorization_code",
                    "code": code,
                    "code_verifier": verifier,
                    "redirect_uri": self.settings.google_redirect_uri,
                    "client_id": self.settings.google_client_id,
                    "client_secret": self.settings.google_client_secret.get_secret_value(),
                },
                timeout=4,
                follow_redirects=False,
            )
            response.raise_for_status()
            payload = response.json()
        except (httpx2.HTTPError, ValueError) as exc:
            raise InvalidGoogleIdentity from exc
        token = payload.get("id_token") if isinstance(payload, dict) else None
        if not isinstance(token, str) or not 1 <= len(token) <= 16384:
            raise InvalidGoogleIdentity
        return self.verify(token, nonce)

    def verify(self, token: str, nonce: str) -> GoogleIdentity:
        try:
            header = jwt.get_unverified_header(token)
            if header.get("alg") != "RS256" or not isinstance(header.get("kid"), str):
                raise InvalidGoogleIdentity
            signing_key = self.jwks.get_signing_key_from_jwt(token).key
            claims = jwt.decode(
                token,
                signing_key,
                algorithms=["RS256"],
                audience=self.settings.google_client_id,
                issuer=self.issuers,
                options={
                    "require": ["iss", "aud", "exp", "iat", "sub", "nonce"],
                    "strict_aud": True,
                },
            )
        except (jwt.PyJWTError, ValueError, TypeError, OverflowError) as exc:
            raise InvalidGoogleIdentity from exc

        token_nonce = claims["nonce"]
        sub = claims["sub"]
        email = claims.get("email")
        if (
            not isinstance(token_nonce, str)
            or not token_nonce.isascii()
            or not compare_digest(token_nonce, nonce)
            or claims.get("azp", self.settings.google_client_id) != self.settings.google_client_id
            or not isinstance(sub, str)
            or re.fullmatch(r"[!-~]{1,255}", sub) is None
            or claims.get("email_verified") is not True
            or not isinstance(email, str)
            or len(email) > 254
            or re.fullmatch(r"[^\s@\x00]+@[^\s@\x00]+", email) is None
        ):
            raise InvalidGoogleIdentity

        name = claims.get("name")
        display_name = (
            name.replace("\x00", "").strip()[:200].rstrip() if isinstance(name, str) else ""
        )
        return GoogleIdentity(sub, email, display_name or None)
