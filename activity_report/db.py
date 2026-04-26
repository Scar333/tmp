from __future__ import annotations

from contextlib import contextmanager
from typing import Iterator

import psycopg

from activity_report.config import PostgresConfig


@contextmanager
def get_connection(config: PostgresConfig) -> Iterator[psycopg.Connection]:
    with psycopg.connect(config.dsn) as connection:
        yield connection

