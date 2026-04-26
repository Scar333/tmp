from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(slots=True)
class PostgresConfig:
    host: str
    port: int
    dbname: str
    user: str
    password: str
    sslmode: str | None = None

    @property
    def dsn(self) -> str:
        base = (
            f"host={self.host} port={self.port} dbname={self.dbname} "
            f"user={self.user} password={self.password}"
        )
        if self.sslmode:
            return f"{base} sslmode={self.sslmode}"
        return base


def load_postgres_config() -> PostgresConfig:
    return PostgresConfig(
        host=os.getenv("PGHOST", "localhost"),
        port=int(os.getenv("PGPORT", "5432")),
        dbname=os.getenv("PGDATABASE", ""),
        user=os.getenv("PGUSER", ""),
        password=os.getenv("PGPASSWORD", ""),
        sslmode=os.getenv("PGSSLMODE"),
    )

