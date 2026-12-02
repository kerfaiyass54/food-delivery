from collections.abc import Iterator

import psycopg
from psycopg.rows import dict_row

from app.config import get_settings


def get_connection() -> Iterator[psycopg.Connection]:
    settings = get_settings()
    with psycopg.connect(settings.database_url, row_factory=dict_row, connect_timeout=5) as conn:
        yield conn
