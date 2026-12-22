from collections.abc import Iterator
from functools import lru_cache
from os import getenv
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import URL, Engine, create_engine, text
from sqlalchemy.orm import Session


class DatabaseConfigError(ValueError):
    """Configuration MySQL incomplète."""


def database_url(*, server_only: bool = False) -> URL:
    load_dotenv(Path(__file__).with_name(".env"), interpolate=False)
    user = getenv("MYSQL_USER")
    database = getenv("MYSQL_DATABASE")
    password = getenv("MYSQL_PASSWORD")
    port = getenv("MYSQL_PORT", "3306")
    if not (user and database and password):
        raise DatabaseConfigError("Renseignez MYSQL_USER, MYSQL_DATABASE et MYSQL_PASSWORD")
    if not port.isdecimal() or not 1 <= int(port) <= 65535:
        raise DatabaseConfigError("Port MySQL invalide")
    return URL.create(
        "mysql+pymysql",
        username=user,
        password=password,
        host=getenv("MYSQL_HOST", "127.0.0.1"),
        port=int(port),
        database=None if server_only else database,
        query={"charset": "utf8mb4"},
    )


@lru_cache(maxsize=1)
def get_engine() -> Engine:
    return create_engine(
        database_url(), pool_pre_ping=True, pool_recycle=1800,
        connect_args={"connect_timeout": 5}, hide_parameters=True,
    )


def get_db() -> Iterator[Session]:
    with Session(get_engine()) as session, session.begin():
        yield session


def check_database() -> bool:
    with get_engine().connect() as connection:
        return connection.scalar(text("SELECT 1")) == 1
