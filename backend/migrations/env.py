from logging.config import fileConfig

from alembic import context

from app.core.config import Settings
from app.db.base import Base
from app.db.session import create_database_engine
from app.models import connectors, workspace  # noqa: F401 -- registra as tabelas do workspace
from app.models.auth import AuthSession, OAuthAttempt  # noqa: F401 -- registra os modelos
from app.models.task import Task  # noqa: F401 -- registra o modelo no metadata do Alembic
from app.models.user import User  # noqa: F401 -- registra o modelo no metadata do Alembic

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def run_migrations_offline() -> None:
    context.configure(
        url=Settings().database_url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    engine = create_database_engine(Settings())
    try:
        with engine.connect() as connection:
            context.configure(
                connection=connection, target_metadata=target_metadata, compare_type=True
            )
            with context.begin_transaction():
                context.run_migrations()
    finally:
        engine.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
