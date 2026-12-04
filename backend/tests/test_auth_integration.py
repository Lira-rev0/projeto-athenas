import os
from collections.abc import Iterator
from urllib.parse import parse_qs, urlsplit

import pytest
from fastapi.testclient import TestClient
from integration_db import get_migration, migration_connection
from sqlalchemy import Engine, func, inspect, select, update
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.db.session import get_engine
from app.main import create_app
from app.models.auth import AuthSession, OAuthAttempt
from app.models.user import User
from app.services.auth import new_secret, secret_hash
from app.services.google_oidc import GoogleIdentity, InvalidGoogleIdentity

pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(
        os.getenv("ATHENAS_RUN_INTEGRATION") != "1", reason="Requer PostgreSQL real"
    ),
]

ORIGIN = "https://athenas.example.test"
HEADERS = {"Origin": ORIGIN}
COOKIE = "__Host-athenas_session"
ATTEMPT = "__Host-athenas_oauth"
CALLBACK = "/auth/google/callback"


@pytest.fixture
def auth_engine(task_engine: Engine) -> Engine:
    with migration_connection(task_engine):
        get_migration("0004_auth_sessions").upgrade()
    return task_engine


@pytest.fixture
def browser(auth_engine: Engine, monkeypatch: pytest.MonkeyPatch) -> Iterator[TestClient]:
    config = Settings(
        web_origin=ORIGIN, google_client_id="test-client", google_client_secret="fictional"
    )
    application = create_app(config)
    application.dependency_overrides[get_engine] = lambda: auth_engine

    def exchange(code: str, verifier: str, nonce: str) -> GoogleIdentity:
        assert len(verifier) == len(nonce) == 43
        if code == "first":
            return GoogleIdentity("google-first", "first@example.test", "Primeira Pessoa")
        if code == "changed":
            return GoogleIdentity("google-first", "second@example.test", None)
        if code == "second":
            return GoogleIdentity("google-second", "second@example.test", "Segunda Pessoa")
        raise InvalidGoogleIdentity

    with TestClient(application, base_url=ORIGIN, follow_redirects=False) as client:
        monkeypatch.setattr(application.state.google_provider, "exchange", exchange)
        yield client


def start(browser: TestClient) -> tuple[str, str]:
    response = browser.post("/auth/google", headers=HEADERS)
    assert response.status_code == 303
    assert response.headers["cache-control"] == "no-store"
    assert response.headers["referrer-policy"] == "no-referrer"
    assert ATTEMPT in response.headers["set-cookie"]
    assert "Max-Age=300" in response.headers["set-cookie"]
    for attr in ("HttpOnly", "Secure", "Path=/", "SameSite=lax"):
        assert attr in response.headers["set-cookie"]
    assert "Domain=" not in response.headers["set-cookie"]
    state = parse_qs(urlsplit(response.headers["location"]).query)["state"][0]
    return state, browser.cookies[ATTEMPT]


def login(browser: TestClient, code: str = "first"):
    state, _ = start(browser)
    response = browser.get(CALLBACK, params={"state": state, "code": code})
    assert response.status_code == 303
    assert response.headers["location"] == "/"
    return response


def test_profile_session_hash_first_login_and_account_refresh(browser, auth_engine):
    response = login(browser)
    cookies = response.headers.get_list("set-cookie")
    assert len(cookies) == 2
    cookie = next(value for value in cookies if value.startswith(COOKIE))
    for attr in ("HttpOnly", "Secure", "Path=/", "SameSite=lax", "Max-Age=28800"):
        assert attr in cookie
    assert "Domain=" not in cookie
    assert ATTEMPT not in browser.cookies
    first_token = browser.cookies[COOKIE]
    first = browser.get("/auth/session")
    assert first.status_code == 200
    assert first.headers["cache-control"] == "no-store"
    assert first.json()["email"] == "first@example.test"

    with Session(auth_engine) as database:
        stored = database.scalars(select(AuthSession)).one()
        assert stored.token_hash == secret_hash(first_token)
        assert stored.token_hash != first_token
        assert str(stored.user_id) == first.json()["id"]
        assert database.scalar(select(func.count()).select_from(OAuthAttempt)) == 0

    login(browser)
    assert browser.get("/auth/session").json() == first.json()
    login(browser, "changed")
    changed = browser.get("/auth/session").json()
    assert changed == {
        "id": first.json()["id"],
        "email": "second@example.test",
        "display_name": None,
        "demo": False,
    }
    assert browser.cookies[COOKIE] != first_token
    with Session(auth_engine) as database:
        assert database.get(AuthSession, secret_hash(first_token)).revoked_at is not None
        assert database.scalar(select(func.count()).select_from(User)) == 1

    login(browser, "second")
    second = browser.get("/auth/session").json()
    assert second["email"] == changed["email"]
    assert second["id"] != changed["id"]


def test_state_is_browser_bound_and_consumed_once(browser, auth_engine):
    state, browser_secret = start(browser)
    with Session(auth_engine) as database:
        attempt = database.scalars(select(OAuthAttempt)).one()
        assert attempt.state_hash == secret_hash(state)
        assert attempt.browser_hash == secret_hash(browser_secret)
    for bad_state, secret in ((new_secret(), browser_secret), (state, new_secret())):
        other = browser.get(
            CALLBACK,
            params={"state": bad_state, "code": "first"},
            headers={"Cookie": f"{ATTEMPT}={secret}"},
        )
        assert other.headers["location"] == "/login?erro=tentativa"
        assert "set-cookie" not in other.headers

    params = {"state": state, "code": "first"}
    assert browser.get(CALLBACK, params=params).headers["location"] == "/"
    replay = browser.get(CALLBACK, params=params, headers={"Cookie": f"{ATTEMPT}={browser_secret}"})
    assert replay.headers["location"] == "/login?erro=tentativa"


def test_expired_attempt(browser, auth_engine):
    state, _ = start(browser)
    with auth_engine.begin() as connection:
        connection.execute(update(OAuthAttempt).values(expires_at=func.now()))
    denied = browser.get(CALLBACK, params={"state": state, "code": "first"})
    assert denied.headers["location"] == "/login?erro=tentativa"
    assert browser.get("/auth/session").status_code == 401


@pytest.mark.parametrize(
    ("provider_params", "error"),
    [
        ({"code": "invalid"}, "identidade"),
        ({"error": "access_denied"}, "cancelado"),
        ({"code": ["first", "second"]}, "identidade"),
    ],
)
def test_callback_failure_consumes_attempt_without_signing_in(browser, provider_params, error):
    state, browser_secret = start(browser)
    failed = browser.get(CALLBACK, params={"state": state, **provider_params})
    assert failed.headers["location"] == f"/login?erro={error}"
    assert browser.get("/auth/session").status_code == 401
    repeated = browser.get(
        CALLBACK,
        params={"state": state, "code": "first"},
        headers={"Cookie": f"{ATTEMPT}={browser_secret}"},
    )
    assert repeated.headers["location"] == "/login?erro=tentativa"


def test_expiration_logout_revocation_and_csrf(browser, auth_engine):
    assert browser.post("/auth/google").status_code == 403
    login(browser)
    logout_token = browser.cookies[COOKIE]
    for origin in (None, "https://other.athenas.example.test", f"{ORIGIN}:8443"):
        headers = {"Origin": origin} if origin else {}
        assert (
            browser.post("/tasks", json={"title": "Bloqueada"}, headers=headers).status_code == 403
        )
        assert browser.post("/auth/logout", headers=headers).status_code == 403
    assert browser.get("/auth/session").status_code == 200
    assert browser.post("/auth/logout", headers=HEADERS).headers["location"] == "/login"
    assert COOKIE not in browser.cookies
    replay = {"Cookie": f"{COOKIE}={logout_token}"}
    assert browser.get("/auth/session", headers=replay).status_code == 401
    with Session(auth_engine) as database:
        assert database.get(AuthSession, secret_hash(logout_token)).revoked_at is not None

    login(browser)
    with auth_engine.begin() as connection:
        connection.execute(
            update(AuthSession)
            .where(AuthSession.token_hash == secret_hash(browser.cookies[COOKIE]))
            .values(expires_at=func.now())
        )
    assert browser.get("/auth/session").status_code == 401
    assert browser.get("/tasks").status_code == 401
    assert browser.post("/tasks", headers=HEADERS, json={"title": "Expirada"}).status_code == 401


def test_signed_in_users_cannot_read_modify_or_assign_other_users_tasks(browser):
    login(browser)
    first = browser.get("/auth/session").json()["id"]
    first_task = browser.post("/tasks", headers=HEADERS, json={"title": "A", "priority": "alta"})
    assert first_task.status_code == 201
    first_path = f"/tasks/{first_task.json()['id']}"

    browser.cookies.clear()
    login(browser, "second")
    assert browser.get(first_path).status_code == 404
    assert browser.patch(first_path, headers=HEADERS, json={"title": "B editou"}).status_code == 404
    assert browser.delete(first_path, headers=HEADERS).status_code == 404
    assert (
        browser.post("/tasks", headers=HEADERS, json={"title": "B", "owner_id": first}).status_code
        == 422
    )
    second_task = browser.post("/tasks", headers=HEADERS, json={"title": "B", "priority": "alta"})
    assert second_task.status_code == 201
    assert (
        browser.post("/tasks", headers=HEADERS, json={"title": "B fora do filtro"}).status_code
        == 201
    )
    query = "/tasks?status=pendente&priority=alta&page_size=1"
    page = browser.get(query).json()
    assert page["total"] == 1
    assert [task["id"] for task in page["items"]] == [second_task.json()["id"]]
    assert browser.get(f"{query}&page=2").json()["items"] == []

    login(browser, "changed")
    assert browser.get(first_path).json()["title"] == "A"
    assert browser.get(f"/tasks/{second_task.json()['id']}").status_code == 404
    assert [task["id"] for task in browser.get(query).json()["items"]] == [first_task.json()["id"]]


def test_auth_migration_downgrade_preserves_ownership(auth_engine):
    migration = get_migration("0004_auth_sessions")
    schema = auth_engine.get_execution_options()["schema_translate_map"][None]
    with migration_connection(auth_engine) as connection:
        migration.downgrade()
        tables = set(inspect(connection).get_table_names(schema=schema))
        assert tables == {"users", "tasks"}
        migration.upgrade()
        assert {"auth_sessions", "oauth_attempts"} <= set(
            inspect(connection).get_table_names(schema=schema)
        )
