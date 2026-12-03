import json
from datetime import UTC, datetime, timedelta
from urllib.parse import parse_qs, urlsplit

import httpx2
import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa

from app.core.config import Settings
from app.services.google_oidc import GoogleIdentity, GoogleOIDC, InvalidGoogleIdentity

CLIENT_ID = "fictional-oauth-client"
NONCE = "test-nonce"


@pytest.fixture(scope="module")
def signing_key() -> rsa.RSAPrivateKey:
    return rsa.generate_private_key(public_exponent=65537, key_size=2048)


@pytest.fixture
def provider(monkeypatch: pytest.MonkeyPatch, signing_key: rsa.RSAPrivateKey) -> GoogleOIDC:
    google = GoogleOIDC(
        Settings(
            _env_file=None,
            postgres_password="fake",
            web_origin="http://localhost:3000",
            google_client_id=CLIENT_ID,
            google_client_secret="fictional-oauth-secret",
        )
    )
    jwk = json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(signing_key.public_key()))
    monkeypatch.setattr(
        google.jwks, "fetch_data", lambda: {"keys": [{**jwk, "kid": "test-key", "use": "sig"}]}
    )
    return google


def signed_token(key: rsa.RSAPrivateKey, **overrides) -> str:
    now = datetime.now(UTC)
    claims = {
        "iss": "https://accounts.google.com",
        "aud": CLIENT_ID,
        "exp": now + timedelta(minutes=5),
        "iat": now,
        "sub": "stable-test-subject",
        "nonce": NONCE,
        "email": "person@example.test",
        "email_verified": True,
        "name": " Pessoa de teste ",
    }
    claims.update(overrides)
    return jwt.encode(claims, key, algorithm="RS256", headers={"kid": "test-key"})


@pytest.mark.parametrize("issuer", ["accounts.google.com", "https://accounts.google.com"])
def test_accepts_only_verified_identity(provider, signing_key, issuer):
    assert provider.verify(signed_token(signing_key, iss=issuer), NONCE) == GoogleIdentity(
        "stable-test-subject", "person@example.test", "Pessoa de teste"
    )


@pytest.mark.parametrize(
    "overrides",
    [
        {"iss": "https://wrong.example.test"},
        {"aud": "unrelated-client"},
        {"aud": [CLIENT_ID, "unrelated-client"]},
        {"azp": "unrelated-client"},
        {"exp": 1},
        {"iat": 9_999_999_999},
        {"nonce": "wrong-nonce"},
        {"nonce": "non-ascii-✓"},
        {"email_verified": False},
        {"email_verified": "true"},
        {"email": "missing-at-sign"},
        {"sub": ""},
        {"sub": "a" * 256},
    ],
)
def test_rejects_invalid_claims(provider, signing_key, overrides):
    with pytest.raises(InvalidGoogleIdentity):
        provider.verify(signed_token(signing_key, **overrides), NONCE)


def test_rejects_bad_signature_and_malformed_token(provider):
    other_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    for token in ("garbage", signed_token(other_key)):
        with pytest.raises(InvalidGoogleIdentity):
            provider.verify(token, NONCE)


def test_exchange_binds_code_to_verifier_and_registered_redirect(
    provider, signing_key, monkeypatch
):
    authorize_url = urlsplit(provider.authorize("state-test", NONCE, "sha256-test"))
    assert authorize_url.netloc == "accounts.google.com"
    assert parse_qs(authorize_url.query) == {
        "client_id": [CLIENT_ID],
        "redirect_uri": ["http://localhost:3000/auth/google/callback"],
        "response_type": ["code"],
        "scope": ["openid email profile"],
        "state": ["state-test"],
        "nonce": [NONCE],
        "code_challenge": ["sha256-test"],
        "code_challenge_method": ["S256"],
    }

    def post(url, *, data, timeout, follow_redirects):
        assert url == "https://oauth2.googleapis.com/token"
        assert timeout > 0 and follow_redirects is False
        assert data == {
            "code": "fictional-code",
            "code_verifier": "fictional-verifier",
            "redirect_uri": "http://localhost:3000/auth/google/callback",
            "grant_type": "authorization_code",
            "client_id": CLIENT_ID,
            "client_secret": "fictional-oauth-secret",
        }
        return httpx2.Response(
            200,
            request=httpx2.Request("POST", url),
            json={"id_token": signed_token(signing_key), "access_token": "unused"},
        )

    monkeypatch.setattr(httpx2, "post", post)
    assert provider.exchange("fictional-code", "fictional-verifier", NONCE).email == (
        "person@example.test"
    )
