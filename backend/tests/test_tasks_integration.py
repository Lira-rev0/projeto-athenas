"""CRUD real em schemas temporarios: nunca apaga tarefas do banco de desenvolvimento."""

import os
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from types import ModuleType
from uuid import UUID, uuid4

import pytest
from alembic.config import Config
from alembic.migration import MigrationContext
from alembic.operations import Operations
from alembic.script import ScriptDirectory
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import Connection, Engine, inspect, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.auth import get_current_user
from app.core.config import Settings
from app.db.session import create_database_engine, get_engine
from app.main import create_app
from app.models.task import Task
from app.models.user import User

pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(
        os.getenv("ATHENAS_RUN_INTEGRATION") != "1",
        reason="Defina ATHENAS_RUN_INTEGRATION=1 com PostgreSQL e migrations disponiveis",
    ),
]


def get_migration(revision: str) -> ModuleType:
    config = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
    migration = ScriptDirectory.from_config(config).get_revision(revision)
    assert migration is not None
    return migration.module


@contextmanager
def migration_connection(engine: Engine) -> Iterator[Connection]:
    schema = engine.get_execution_options()["schema_translate_map"][None]
    with engine.begin() as connection:
        connection.execute(text(f'SET LOCAL search_path TO "{schema}", public'))
        with Operations.context(MigrationContext.configure(connection)):
            yield connection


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


@pytest.fixture
def task_users(task_engine: Engine) -> tuple[User, User]:
    first = User(email="first@example.test", google_sub="fake-google-first")
    second = User(email="second@example.test", google_sub="fake-google-second")
    with Session(task_engine, expire_on_commit=False) as session:
        session.add_all([first, second])
        session.commit()
    return first, second


def task_application(engine: Engine, user: User) -> FastAPI:
    application = create_app(Settings())
    application.dependency_overrides[get_engine] = lambda: engine
    application.dependency_overrides[get_current_user] = lambda: user
    return application


@pytest.fixture
def task_client(task_engine: Engine, task_users: tuple[User, User]) -> Iterator[TestClient]:
    with TestClient(task_application(task_engine, task_users[0])) as client:
        yield client


@pytest.fixture
def other_task_client(task_engine: Engine, task_users: tuple[User, User]) -> Iterator[TestClient]:
    with TestClient(task_application(task_engine, task_users[1])) as client:
        yield client


def create_task(client: TestClient, **fields: object) -> dict:
    response = client.post("/tasks", json={"title": "Preparar demonstracao ficticia", **fields})
    assert response.status_code == 201, response.text
    return response.json()


def test_create_defaults_and_committed_persistence(
    task_client: TestClient, task_engine: Engine
) -> None:
    task = create_task(task_client, title="  Preparar demonstracao  ")

    assert UUID(task["id"]).version == 4
    assert task["title"] == "Preparar demonstracao"
    assert task["status"] == "pendente"
    assert task["priority"] == "media"
    assert task["description"] is None
    assert task["due_at"] is None
    assert datetime.fromisoformat(task["created_at"]).tzinfo is not None
    assert datetime.fromisoformat(task["updated_at"]).tzinfo is not None
    # Uma nova conexao enxerga o commit realizado pela sessao HTTP.
    with task_engine.connect() as connection:
        row = connection.execute(select(Task).where(Task.id == UUID(task["id"]))).one()
        assert row.title == "Preparar demonstracao"
        assert row.created_at.tzinfo is not None
    assert task_engine.pool.checkedout() == 0


def test_create_preserves_due_instant(task_client: TestClient) -> None:
    task = create_task(
        task_client,
        description="Somente dados ficticios",
        priority="alta",
        due_at="2030-03-10T14:30:00-03:00",
    )

    detail = task_client.get(f"/tasks/{task['id']}")
    assert detail.status_code == 200
    assert detail.json()["description"] == "Somente dados ficticios"
    assert detail.json()["priority"] == "alta"
    assert datetime.fromisoformat(detail.json()["due_at"]) == datetime(
        2030, 3, 10, 17, 30, tzinfo=UTC
    )


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"title": ""},
        {"title": " \t\n "},
        {"title": "x" * 201},
        {"title": "Teste", "description": "x" * 5001},
        {"title": "Teste", "status": "desconhecido"},
        {"title": "Teste", "priority": "desconhecida"},
        {"title": "Teste", "due_at": "2030-01-01T10:00:00"},
        {"title": "Teste", "due_at": "data-invalida"},
    ],
)
def test_invalid_creation_does_not_persist(task_client: TestClient, payload: dict) -> None:
    assert task_client.post("/tasks", json=payload).status_code == 422
    assert task_client.get("/tasks").json() == {"items": [], "total": 0, "page": 1, "page_size": 10}


def test_empty_list(task_client: TestClient) -> None:
    response = task_client.get("/tasks")
    assert response.status_code == 200
    assert response.json() == {"items": [], "total": 0, "page": 1, "page_size": 10}
    assert task_client.get("/tasks?page=3&page_size=2").json() == {
        "items": [],
        "total": 0,
        "page": 3,
        "page_size": 2,
    }


def test_list_order_and_combined_filters(task_client: TestClient, task_engine: Engine) -> None:
    first = create_task(task_client, priority="alta")
    second = create_task(task_client, status="em_andamento", priority="alta")
    third = create_task(task_client, priority="baixa")
    tasks = task_client.get("/tasks").json()
    assert tasks["total"] == 3
    assert [task["id"] for task in tasks["items"]] == [third["id"], second["id"], first["id"]]
    pending = task_client.get("/tasks?status=pendente").json()
    assert pending["total"] == 2
    assert [task["id"] for task in pending["items"]] == [
        third["id"],
        first["id"],
    ]
    high_priority = task_client.get("/tasks?priority=alta").json()
    assert high_priority["total"] == 2
    assert [task["id"] for task in high_priority["items"]] == [
        second["id"],
        first["id"],
    ]
    filtered = task_client.get("/tasks?status=em_andamento&priority=alta")
    assert filtered.json()["total"] == 1
    assert [task["id"] for task in filtered.json()["items"]] == [second["id"]]
    assert task_client.get("/tasks?status=em_andamento&priority=baixa").json() == {
        "items": [],
        "total": 0,
        "page": 1,
        "page_size": 10,
    }
    assert task_client.get("/tasks?status=invalido").status_code == 422
    assert task_client.get("/tasks?priority=invalida").status_code == 422
    # Empates no timestamp tambem tem ordem estavel.
    with task_engine.begin() as connection:
        connection.execute(
            Task.__table__.update().values(created_at=datetime(2030, 1, 1, tzinfo=UTC))
        )
    ids = [task["id"] for task in task_client.get("/tasks").json()["items"]]
    assert ids == sorted(ids, reverse=True)
    paged_ids = [
        task_client.get(f"/tasks?page={page}&page_size=1").json()["items"][0]["id"]
        for page in range(1, 4)
    ]
    assert paged_ids == ids


def test_pagination_defaults_boundaries_and_out_of_range(task_client: TestClient) -> None:
    created = [create_task(task_client, title=f"Tarefa ficticia {index}") for index in range(11)]
    expected_ids = [task["id"] for task in reversed(created)]

    first = task_client.get("/tasks").json()
    assert first["total"] == 11
    assert first["page"] == 1
    assert first["page_size"] == 10
    assert [task["id"] for task in first["items"]] == expected_ids[:10]

    for page, page_size in ((2, 10), (3, 10), (1, 1), (1, 100), (2_147_483_647, 100)):
        response = task_client.get("/tasks", params={"page": page, "page_size": page_size})
        assert response.status_code == 200
        result = response.json()
        assert result["total"] == 11
        assert result["page"] == page
        assert result["page_size"] == page_size
        start = (page - 1) * page_size
        assert [task["id"] for task in result["items"]] == expected_ids[start : start + page_size]


def test_pagination_counts_all_matches_before_limiting(task_client: TestClient) -> None:
    matches = [create_task(task_client, priority="alta") for _ in range(3)]
    create_task(task_client, priority="baixa")
    create_task(task_client, status="concluida", priority="alta")

    results = [
        task_client.get(
            "/tasks",
            params={"status": "pendente", "priority": "alta", "page": page, "page_size": 2},
        ).json()
        for page in range(1, 4)
    ]
    assert [result["total"] for result in results] == [3, 3, 3]
    assert [len(result["items"]) for result in results] == [2, 1, 0]
    assert [task["id"] for result in results for task in result["items"]] == [
        task["id"] for task in reversed(matches)
    ]


def test_patch_all_editable_fields_persists_and_preserves_identity(
    task_client: TestClient, task_engine: Engine
) -> None:
    task = create_task(task_client)
    response = task_client.patch(
        f"/tasks/{task['id']}",
        json={
            "title": "  Revisar demonstracao ficticia  ",
            "description": "Descricao revisada",
            "status": "em_andamento",
            "priority": "urgente",
            "due_at": "2030-10-15T14:30:00-03:00",
        },
    )
    assert response.status_code == 200
    updated = response.json()
    assert updated["id"] == task["id"]
    assert updated["created_at"] == task["created_at"]
    assert updated["title"] == "Revisar demonstracao ficticia"
    assert updated["description"] == "Descricao revisada"
    assert updated["status"] == "em_andamento"
    assert updated["priority"] == "urgente"
    assert datetime.fromisoformat(updated["due_at"]) == datetime(2030, 10, 15, 17, 30, tzinfo=UTC)
    assert datetime.fromisoformat(updated["updated_at"]) > datetime.fromisoformat(
        task["updated_at"]
    )
    assert task_client.get(f"/tasks/{task['id']}").json() == updated
    with task_engine.connect() as connection:
        row = connection.execute(select(Task).where(Task.id == UUID(task["id"]))).one()
        assert row.title == updated["title"]
        assert row.description == updated["description"]
        assert row.status == updated["status"]
        assert row.priority == updated["priority"]
        assert row.due_at == datetime.fromisoformat(updated["due_at"])


def test_patch_preserves_omitted_fields_and_updates_timestamp(task_client: TestClient) -> None:
    task = create_task(
        task_client,
        description="Manter descricao",
        priority="urgente",
        due_at="2030-01-01T12:00:00Z",
    )
    response = task_client.patch(f"/tasks/{task['id']}", json={"title": "Titulo revisado"})
    assert response.status_code == 200
    updated = response.json()
    assert updated["title"] == "Titulo revisado"
    for field in ("id", "description", "status", "priority", "due_at", "created_at"):
        assert updated[field] == task[field]
    assert datetime.fromisoformat(updated["updated_at"]) > datetime.fromisoformat(
        task["updated_at"]
    )
    assert task_client.get(f"/tasks/{task['id']}").json() == updated


def test_patch_changes_status_and_clears_optional_fields(task_client: TestClient) -> None:
    task = create_task(task_client, description="Remover", due_at="2030-01-01T12:00:00Z")
    response = task_client.patch(
        f"/tasks/{task['id']}",
        json={"status": "concluida", "priority": "baixa", "description": None, "due_at": None},
    )
    assert response.status_code == 200
    assert response.json()["status"] == "concluida"
    assert response.json()["priority"] == "baixa"
    assert response.json()["description"] is None
    assert response.json()["due_at"] is None


@pytest.mark.parametrize(
    "patch", [{"title": None}, {"status": None}, {"priority": None}, {"title": " "}]
)
def test_invalid_patch_preserves_task(task_client: TestClient, patch: dict) -> None:
    task = create_task(task_client)
    assert task_client.patch(f"/tasks/{task['id']}", json=patch).status_code == 422
    assert task_client.get(f"/tasks/{task['id']}").json() == task


def test_empty_patch_is_noop(task_client: TestClient) -> None:
    task = create_task(task_client)
    response = task_client.patch(f"/tasks/{task['id']}", json={})
    assert response.status_code == 200
    assert response.json() == task


def test_delete_is_committed(task_client: TestClient, task_engine: Engine) -> None:
    task = create_task(task_client)
    response = task_client.delete(f"/tasks/{task['id']}")
    assert response.status_code == 204
    assert response.content == b""
    assert task_client.get(f"/tasks/{task['id']}").status_code == 404
    with task_engine.connect() as connection:
        assert connection.execute(select(Task.id)).all() == []


@pytest.mark.parametrize("method", ["get", "patch", "delete"])
def test_missing_task_returns_404(task_client: TestClient, method: str) -> None:
    kwargs = {"json": {"status": "concluida"}} if method == "patch" else {}
    assert task_client.request(method, f"/tasks/{uuid4()}", **kwargs).status_code == 404


def test_invalid_uuid_returns_422(task_client: TestClient) -> None:
    assert task_client.get("/tasks/not-a-uuid").status_code == 422


def test_database_constraints_and_transaction_recovery(
    task_engine: Engine, task_users: tuple[User, User]
) -> None:
    owner_id = task_users[0].id
    for invalid in ({"title": " "}, {"status": "invalido"}, {"priority": "outra"}):
        with pytest.raises(IntegrityError), task_engine.begin() as connection:
            values = {"title": "Valida", "owner_id": owner_id, **invalid}
            connection.execute(Task.__table__.insert().values(**values))
    with task_engine.begin() as connection:
        connection.execute(Task.__table__.insert().values(title="Apos rollback", owner_id=owner_id))
    with task_engine.connect() as connection:
        assert connection.execute(select(Task.title)).scalars().all() == ["Apos rollback"]


def test_task_migration_downgrade_and_upgrade(legacy_task_engine: Engine) -> None:
    schema = legacy_task_engine.get_execution_options()["schema_translate_map"][None]
    migration = get_migration("0002_create_tasks")
    with migration_connection(legacy_task_engine) as connection:
        migration.downgrade()
        assert not inspect(connection).has_table("tasks", schema=schema)
        migration.upgrade()
        assert inspect(connection).has_table("tasks", schema=schema)


def test_owners_only_see_their_tasks_and_filtered_totals(
    task_client: TestClient,
    other_task_client: TestClient,
    task_engine: Engine,
    task_users: tuple[User, User],
) -> None:
    first = create_task(task_client, priority="alta")
    second = create_task(task_client, priority="alta")
    completed = create_task(task_client, priority="alta", status="concluida")
    other = create_task(other_task_client, priority="alta")
    assert task_client.get(f"/tasks/{first['id']}").json() == first
    assert other_task_client.get(f"/tasks/{other['id']}").json() == other

    first_page = task_client.get("/tasks").json()
    assert first_page["total"] == 3
    assert [task["id"] for task in first_page["items"]] == [
        completed["id"],
        second["id"],
        first["id"],
    ]
    assert other_task_client.get("/tasks").json()["items"] == [other]

    query = "/tasks?status=pendente&priority=alta&page_size=1"
    assert task_client.get(query).json() == {
        "items": [second],
        "total": 2,
        "page": 1,
        "page_size": 1,
    }
    assert task_client.get(f"{query}&page=2").json() == {
        "items": [first],
        "total": 2,
        "page": 2,
        "page_size": 1,
    }
    assert other_task_client.get(query).json() == {
        "items": [other],
        "total": 1,
        "page": 1,
        "page_size": 1,
    }
    assert other_task_client.get(f"{query}&page=2").json() == {
        "items": [],
        "total": 1,
        "page": 2,
        "page_size": 1,
    }
    with task_engine.connect() as connection:
        owners = dict(connection.execute(select(Task.id, Task.owner_id)).tuples().all())
    assert owners == {
        UUID(first["id"]): task_users[0].id,
        UUID(second["id"]): task_users[0].id,
        UUID(completed["id"]): task_users[0].id,
        UUID(other["id"]): task_users[1].id,
    }


@pytest.mark.parametrize("method", ["GET", "PATCH", "DELETE"])
def test_foreign_task_and_missing_task_have_the_same_response(
    task_client: TestClient, other_task_client: TestClient, method: str
) -> None:
    task = create_task(task_client)
    kwargs = {"json": {"title": "Alteracao indevida"}} if method == "PATCH" else {}
    for task_id in (task["id"], uuid4()):
        response = other_task_client.request(method, f"/tasks/{task_id}", **kwargs)
        assert response.status_code == 404
        assert response.json() == {"detail": "Task not found"}
    assert task_client.get(f"/tasks/{task['id']}").json() == task


@pytest.mark.parametrize("field", ["owner_id", "user_id"])
def test_task_writes_reject_client_supplied_ownership(
    task_client: TestClient,
    other_task_client: TestClient,
    task_users: tuple[User, User],
    field: str,
) -> None:
    owner = {field: str(task_users[1].id)}
    assert (
        task_client.post("/tasks", json={"title": "Atribuicao indevida", **owner}).status_code
        == 422
    )
    task = create_task(task_client)
    path = f"/tasks/{task['id']}"
    assert task_client.patch(path, json=owner).status_code == 422
    assert task_client.get(path).json() == task
    assert task_client.get("/tasks").json()["total"] == 1
    assert other_task_client.get("/tasks").json()["total"] == 0


def test_anonymous_request_cannot_use_a_real_user_id_as_credentials(
    task_client: TestClient, task_users: tuple[User, User]
) -> None:
    task = create_task(task_client)
    owner_id = str(task_users[0].id)
    with TestClient(create_app(Settings())) as client:
        client.cookies.set("session", owner_id)
        response = client.get(
            f"/tasks/{task['id']}",
            params={"owner_id": owner_id},
            headers={"X-User-ID": owner_id, "Authorization": f"Bearer {owner_id}"},
        )
    assert response.status_code == 401
    assert response.json() == {"detail": "Authentication required"}


def test_database_requires_a_real_owner_and_restricts_user_deletion(
    task_client: TestClient, task_engine: Engine, task_users: tuple[User, User]
) -> None:
    insert = Task.__table__.insert().values(title="Gravacao direta")
    for owner_id, constraint in (
        (None, "ck_tasks_owner_required"),
        (uuid4(), "fk_tasks_owner_id_users"),
    ):
        with pytest.raises(IntegrityError, match=constraint), task_engine.begin() as connection:
            connection.execute(insert.values(owner_id=owner_id))

    task = create_task(task_client)
    detach = Task.__table__.update().where(Task.id == UUID(task["id"])).values(owner_id=None)
    with (
        pytest.raises(IntegrityError, match="ck_tasks_owner_required"),
        task_engine.begin() as conn,
    ):
        conn.execute(detach)
    delete_user = User.__table__.delete().where(User.id == task_users[0].id)
    with (
        pytest.raises(IntegrityError, match="fk_tasks_owner_id_users"),
        task_engine.begin() as conn,
    ):
        conn.execute(delete_user)
    assert task_client.get(f"/tasks/{task['id']}").json() == task


def test_google_subject_is_unique_case_sensitive_and_independent_of_email(
    task_engine: Engine,
) -> None:
    insert = User.__table__.insert().values(email="shared@example.test")
    with task_engine.begin() as connection:
        for subject in ("GoogleSub", "googlesub", None, None):
            connection.execute(insert.values(google_sub=subject))
    with pytest.raises(IntegrityError, match="uq_users_google_sub"), task_engine.begin() as conn:
        conn.execute(insert.values(email="changed@example.test", google_sub="GoogleSub"))


@pytest.mark.parametrize(
    ("invalid", "constraint"),
    [
        ({"email": "invalido"}, "ck_users_email"),
        ({"email": "invalid address@example.test"}, "ck_users_email"),
        ({"display_name": "\t  "}, "ck_users_display_name"),
        ({"google_sub": ""}, "ck_users_google_sub"),
        ({"google_sub": "with space"}, "ck_users_google_sub"),
    ],
)
def test_invalid_user_fields_are_rejected(
    task_engine: Engine, invalid: dict, constraint: str
) -> None:
    with pytest.raises(IntegrityError, match=constraint), task_engine.begin() as connection:
        connection.execute(
            User.__table__.insert().values(**{"email": "user@example.test", **invalid})
        )


def test_ownership_migration_preserves_and_hides_legacy_tasks(legacy_task_engine: Engine) -> None:
    migration = get_migration("0003_add_task_ownership")
    with migration_connection(legacy_task_engine) as connection:
        original = (
            connection.execute(
                text("""
            INSERT INTO tasks (title, description, priority, due_at)
            VALUES ('Tarefa legada', 'Preservar', 'alta', '2030-04-10T12:00:00Z')
            RETURNING *
        """)
            )
            .mappings()
            .one()
        )
        migration.upgrade()
        after = dict(connection.execute(text("SELECT * FROM tasks")).mappings().one())
        assert after.pop("owner_id") is None
        assert after == original

    user = User(email="legacy-review@example.test")
    with Session(legacy_task_engine, expire_on_commit=False) as session:
        session.add(user)
        session.commit()
    path = f"/tasks/{original['id']}"
    with TestClient(task_application(legacy_task_engine, user)) as client:
        assert client.get("/tasks?priority=alta").json() == {
            "items": [],
            "total": 0,
            "page": 1,
            "page_size": 10,
        }
        assert client.get(path).status_code == 404
        assert client.patch(path, json={"title": "Inacessivel"}).status_code == 404
        assert client.delete(path).status_code == 404

        # Uma atribuicao explicita ao UUID correto torna a tarefa acessivel ao proprietario.
        with migration_connection(legacy_task_engine) as connection:
            connection.execute(
                text("UPDATE tasks SET owner_id = :owner WHERE id = :id AND owner_id IS NULL"),
                {"owner": user.id, "id": original["id"]},
            )
        assert client.get(path).json()["title"] == original["title"]

    with migration_connection(legacy_task_engine) as connection:
        migration.downgrade()
        assert connection.execute(text("SELECT * FROM tasks")).mappings().one() == original
        migration.upgrade()
        assert connection.execute(text("SELECT owner_id FROM tasks")).one() == (None,)


def test_commit_failure_rolls_back_real_task_mutations(
    task_client: TestClient, task_engine: Engine
) -> None:
    task = create_task(task_client)
    path = f"/tasks/{task['id']}"
    with migration_connection(task_engine) as connection:
        connection.execute(
            text("""
            CREATE FUNCTION reject_task_commit() RETURNS trigger LANGUAGE plpgsql AS $$
            BEGIN
                RAISE EXCEPTION 'test-only deferred commit failure';
            END;
            $$
        """)
        )
        connection.execute(
            text("""
            CREATE CONSTRAINT TRIGGER test_task_commit_failure
            AFTER INSERT OR UPDATE OR DELETE ON tasks DEFERRABLE INITIALLY DEFERRED
            FOR EACH ROW EXECUTE FUNCTION reject_task_commit()
        """)
        )

    responses = [
        task_client.post("/tasks", json={"title": "Falha no commit de criacao"}),
        task_client.patch(path, json={"title": "Falha no commit de edicao"}),
        task_client.delete(path),
    ]
    for response in responses:
        assert response.status_code == 503
        assert response.json() == {"detail": "Database unavailable"}
    assert task_client.get(path).json() == task
    assert task_client.get("/tasks").json()["items"] == [task]

    with migration_connection(task_engine) as connection:
        connection.execute(text("DROP TRIGGER test_task_commit_failure ON tasks"))
    assert task_client.delete(path).status_code == 204
