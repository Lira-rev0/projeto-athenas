from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from types import ModuleType

from alembic.config import Config
from alembic.migration import MigrationContext
from alembic.operations import Operations
from alembic.script import ScriptDirectory
from sqlalchemy import Connection, Engine, text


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
