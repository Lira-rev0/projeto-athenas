from collections.abc import Iterator
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session


@pytest.fixture
def task_session() -> Iterator[MagicMock]:
    with patch("app.db.session.Session") as factory:
        session = MagicMock(spec=Session)
        factory.return_value.__enter__.return_value = session
        session.scalars.return_value = []
        session.scalar.return_value = 0
        yield session
        factory.return_value.__exit__.assert_called_once()


def test_successful_request_commits_and_exits_session(
    authenticated_client: TestClient, task_session: MagicMock
) -> None:
    response = authenticated_client.get("/tasks")

    assert response.status_code == 200
    assert response.json() == {"items": [], "total": 0, "page": 1, "page_size": 10}
    task_session.commit.assert_called_once()
    task_session.rollback.assert_not_called()


@pytest.mark.parametrize(
    "query",
    [
        "page=0",
        "page=-1",
        "page=1.5",
        "page=invalid",
        "page=2147483648",
        "page=999999999999999999999999999999999999",
        "page_size=0",
        "page_size=-1",
        "page_size=101",
        "page_size=1.5",
        "page_size=invalid",
    ],
)
def test_invalid_pagination_returns_422_without_querying_database(
    authenticated_client: TestClient, task_session: MagicMock, query: str
) -> None:
    response = authenticated_client.get(f"/tasks?{query}")

    assert response.status_code == 422
    task_session.scalar.assert_not_called()
    task_session.scalars.assert_not_called()


@pytest.mark.parametrize("failure_at", ["scalar", "scalars", "commit"])
def test_database_failure_rolls_back_before_http_response(
    authenticated_client: TestClient,
    task_session: MagicMock,
    failure_at: str,
    caplog: pytest.LogCaptureFixture,
) -> None:
    getattr(task_session, failure_at).side_effect = OperationalError(
        "private-sql", {}, Exception("sensitive-database-details")
    )

    response = authenticated_client.get("/tasks")

    assert response.status_code == 503
    assert response.json() == {"detail": "Database unavailable"}
    task_session.rollback.assert_called_once()
    assert "private-sql" not in caplog.text
    assert "sensitive-database-details" not in caplog.text


def test_not_found_rolls_back_and_preserves_http_error(
    authenticated_client: TestClient, task_session: MagicMock
) -> None:
    task_session.scalar.return_value = None

    response = authenticated_client.get("/tasks/00000000-0000-0000-0000-000000000001")

    assert response.status_code == 404
    assert response.json() == {"detail": "Task not found"}
    task_session.rollback.assert_called_once()
    task_session.commit.assert_not_called()


def test_unexpected_error_rolls_back_and_propagates(
    authenticated_client: TestClient, task_session: MagicMock
) -> None:
    task_session.scalars.side_effect = RuntimeError("Application error")

    with pytest.raises(RuntimeError, match="Application error"):
        authenticated_client.get("/tasks")

    task_session.rollback.assert_called_once()
    task_session.commit.assert_not_called()


@pytest.mark.parametrize(
    ("method", "path", "payload"),
    [
        ("GET", "/tasks", None),
        ("POST", "/tasks", {"title": "Tarefa ficticia"}),
        ("GET", "/tasks/00000000-0000-0000-0000-000000000001", None),
        ("PATCH", "/tasks/00000000-0000-0000-0000-000000000001", {"status": "concluida"}),
        ("DELETE", "/tasks/00000000-0000-0000-0000-000000000001", None),
    ],
)
def test_anonymous_request_rejects_client_identity_without_opening_session(
    client: TestClient, method: str, path: str, payload: dict | None
) -> None:
    user_id = "00000000-0000-0000-0000-000000000002"
    client.cookies.set("session", user_id)
    with patch("app.db.session.Session") as factory:
        response = client.request(
            method,
            path,
            json=payload,
            params={"user_id": user_id, "owner_id": user_id},
            headers={"X-User-ID": user_id, "Authorization": f"Bearer {user_id}"},
        )

    assert response.status_code == 401
    assert response.json() == {"detail": "Authentication required"}
    factory.assert_not_called()
