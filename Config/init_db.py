"""Create the configured MySQL database if missing and apply pending migrations."""
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect
from sqlalchemy.pool import NullPool
from sqlalchemy.schema import CreateSchema

from .database import DatabaseConfigError, database_url


def initialize() -> None:
    name = database_url().database
    server = create_engine(
        database_url(server_only=True), poolclass=NullPool, connect_args={"connect_timeout": 5}
    )
    with server.begin() as connection:
        if not inspect(connection).has_schema(name):
            connection.execute(CreateSchema(name, if_not_exists=True))

    config = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
    command.upgrade(config, "head")
    print("Base MySQL à jour.")


if __name__ == "__main__":
    try:
        initialize()
    except DatabaseConfigError as error:
        raise SystemExit(f"Config/.env : {error}") from None
