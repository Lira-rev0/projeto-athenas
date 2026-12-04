import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.core.config import Settings
from app.main import create_app


@pytest.mark.parametrize(("client_id", "secret"), [("", ""), ("test", ""), ("", "test")])
def test_login_fails_closed_without_complete_credentials(client_id: str, secret: str):
    settings = Settings(
        _env_file=None,
        postgres_password="test-only",
        google_client_id=client_id,
        google_client_secret=secret,
    )
    with TestClient(create_app(settings), follow_redirects=False) as client:
        status = client.get("/auth/status")
        assert status.json() == {"google_configured": False, "demo_enabled": False}
        assert status.headers["cache-control"] == "no-store"
        attempt = client.post("/auth/google", headers={"Origin": settings.web_origin})
        assert attempt.status_code == 303
        assert attempt.headers["location"] == "/login?erro=configuracao"
        assert "set-cookie" not in attempt.headers
        assert client.get("/auth/session").status_code == 401
        assert client.get("/auth/google/callback?code=x&state=y").headers["location"] == (
            "/login?erro=configuracao"
        )


@pytest.mark.parametrize(
    "origin",
    ["http://athenas.example.test", "https://athenas.example.test/path", "https://a.test?a=b"],
)
def test_rejects_unsafe_public_origin(origin: str):
    with pytest.raises(ValidationError, match="WEB_ORIGIN"):
        Settings(_env_file=None, postgres_password="test-only", web_origin=origin)
