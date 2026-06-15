"""Database repository implementations."""

from .sqlite_repository import SQLiteDatabaseRepository

IDatabaseRepository = SQLiteDatabaseRepository

__all__ = [
    "SQLiteDatabaseRepository",
    "IDatabaseRepository"
]