from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class DatabaseType(str, Enum):
    POSTGRESQL = "postgresql"
    MYSQL = "mysql"
    SQLITE = "sqlite"


@dataclass(slots=True)
class DatabaseConfig:
    db_type: DatabaseType
    host: str = "localhost"
    port: int | None = None
    user: str | None = None
    password: str | None = None
    database: str = "syserp"
    sqlite_path: str | None = None


class DatabaseProvider:
    """Capa desacoplada de conexion; devuelve DSN por tipo de base."""

    def __init__(self, config: DatabaseConfig) -> None:
        self.config = config

    def connection_string(self) -> str:
        cfg = self.config
        if cfg.db_type == DatabaseType.POSTGRESQL:
            return (
                f"postgresql://{cfg.user}:{cfg.password}@{cfg.host}:{cfg.port or 5432}/{cfg.database}"
            )
        if cfg.db_type == DatabaseType.MYSQL:
            return f"mysql://{cfg.user}:{cfg.password}@{cfg.host}:{cfg.port or 3306}/{cfg.database}"
        if cfg.db_type == DatabaseType.SQLITE:
            path = cfg.sqlite_path or "syserp.db"
            return f"sqlite:///{path}"
        raise ValueError(f"Unsupported database type: {cfg.db_type}")
