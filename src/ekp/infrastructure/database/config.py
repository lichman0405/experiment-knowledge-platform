"""Database configuration."""

import os
from dataclasses import dataclass, field


@dataclass
class DatabaseConfig:
    """Configuration for the PostgreSQL connection."""

    host: str = field(default_factory=lambda: os.getenv("DB_HOST", "localhost"))
    port: int = field(default_factory=lambda: int(os.getenv("DB_PORT", "5432")))
    user: str = field(default_factory=lambda: os.getenv("DB_USER", "ekp"))
    password: str = field(default_factory=lambda: os.getenv("DB_PASSWORD", "ekp_dev_password"))
    database: str = field(default_factory=lambda: os.getenv("DB_NAME", "ekp_dev"))

    @property
    def url(self) -> str:
        """Async database URL for SQLAlchemy."""
        return (
            f"postgresql+asyncpg://{self.user}:{self.password}"
            f"@{self.host}:{self.port}/{self.database}"
        )

    @property
    def sync_url(self) -> str:
        """Sync database URL for Alembic migrations."""
        return f"postgresql://{self.user}:{self.password}@{self.host}:{self.port}/{self.database}"


_default_config = DatabaseConfig()


def get_database_config() -> DatabaseConfig:
    return _default_config
