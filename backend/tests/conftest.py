from collections.abc import Iterator
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.api.auth import get_current_user
from app.core.config import Settings
from app.main import create_app
from app.models.user import User


@pytest.fixture
def client() -> Iterator[TestClient]:
    settings = Settings(_env_file=None, postgres_password="test-only")
    with TestClient(create_app(settings)) as test_client:
        yield test_client


@pytest.fixture
def authenticated_client(client: TestClient) -> TestClient:
    user = User(id=uuid4(), email="unit@example.test")
    client.app.dependency_overrides[get_current_user] = lambda: user
    return client
