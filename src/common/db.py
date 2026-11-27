"""PostgreSQL connection and query helpers."""

from contextlib import contextmanager
from typing import Iterator

import psycopg
from psycopg.rows import dict_row

from src.common.config import Settings


@contextmanager
def get_connection(settings: Settings, autocommit: bool = False) -> Iterator[psycopg.Connection]:
    """Open a managed PostgreSQL connection with explicit close on exit."""
    conn = psycopg.connect(
        host=settings.postgres_host,
        port=settings.postgres_port,
        dbname=settings.postgres_db,
        user=settings.postgres_user,
        password=settings.postgres_password,
        autocommit=autocommit,
        row_factory=dict_row,
    )
    try:
        yield conn
    finally:
        conn.close()
