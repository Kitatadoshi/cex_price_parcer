"""Configuration helpers for the tick collector."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal

from .collector import ExchangeConfig
from .storage import BaseStorage, CSVStorage, MongoDBStorage, PostgresStorage, SQLiteStorage

StorageType = Literal["csv", "sqlite", "mongodb", "postgres"]


@dataclass(slots=True)
class StorageConfig:
    """Configuration for a storage backend."""

    backend: StorageType
    options: dict[str, Any] = field(default_factory=dict)

    def create_storage(self) -> BaseStorage:
        if self.backend == "csv":
            directory = self.options.get("directory", "data")
            return CSVStorage(directory)
        if self.backend == "sqlite":
            database = self.options.get("database", "ticks.db")
            return SQLiteStorage(database)
        if self.backend == "mongodb":
            uri = self.options.get("uri", "mongodb://localhost:27017")
            database = self.options.get("database", "ticks")
            collection = self.options.get("collection", "ticks")
            return MongoDBStorage(uri=uri, database=database, collection=collection)
        if self.backend == "postgres":
            dsn = self.options.get("dsn", "postgresql://localhost:5432/postgres")
            schema = self.options.get("schema", "public")
            table = self.options.get("table", "ticks")
            return PostgresStorage(dsn=dsn, schema=schema, table=table)
        raise ValueError(f"Unsupported storage backend: {self.backend}")


def build_exchange_configs(exchanges: dict[str, Any]) -> list[ExchangeConfig]:
    """Construct :class:`ExchangeConfig` objects from a dictionary configuration."""

    configs: list[ExchangeConfig] = []
    for exchange_id, payload in exchanges.items():
        symbols = payload.get("symbols")
        if not symbols:
            raise ValueError(f"Exchange {exchange_id} requires a non-empty list of symbols")
        params = payload.get("params", {})
        enable_rate_limit = payload.get("enable_rate_limit", True)
        fetch_limit = payload.get("fetch_limit")
        configs.append(
            ExchangeConfig(
                exchange_id=exchange_id,
                symbols=list(symbols),
                params=params,
                enable_rate_limit=enable_rate_limit,
                fetch_limit=fetch_limit,
            )
        )
    return configs
