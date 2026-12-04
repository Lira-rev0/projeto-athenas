from collections.abc import Iterator
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from integration_db import get_migration, migration_connection
from sqlalchemy import Engine, text

from app.api.auth import get_current_user
from app.core.config import Settings
from app.db.session import create_database_engine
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


@pytest.fixture
def legacy_task_engine() -> Iterator[Engine]:
    engine = create_database_engine(Settings())
    schema = f"athenas_test_{uuid4().hex}"
    isolated = engine.execution_options(schema_translate_map={None: schema})
    try:
        with engine.begin() as connection:
            connection.execute(text(f'CREATE SCHEMA "{schema}"'))
        with migration_connection(isolated):
            get_migration("0002_create_tasks").upgrade()
        yield isolated
    finally:
        # O nome e gerado neste teste; nenhum schema existente e reutilizado.
        with engine.begin() as connection:
            connection.execute(text(f'DROP SCHEMA IF EXISTS "{schema}" CASCADE'))
        engine.dispose()


@pytest.fixture
def task_engine(legacy_task_engine: Engine) -> Engine:
    with migration_connection(legacy_task_engine):
        get_migration("0003_add_task_ownership").upgrade()
    return legacy_task_engine
