"""MongoDB storage backend implemented with Motor."""

from __future__ import annotations

from typing import Iterable

from motor.motor_asyncio import AsyncIOMotorClient

from ..models import SecondTick
from .base import BaseStorage, require_non_empty


class MongoDBStorage(BaseStorage):
    """Persist ticks to a MongoDB collection."""

    def __init__(self, uri: str, database: str, collection: str = "ticks") -> None:
        self._client = AsyncIOMotorClient(uri)
        self._collection = self._client[database][collection]

    async def save_ticks(self, ticks: Iterable[SecondTick]) -> None:
        batch = require_non_empty(ticks)
        if not batch:
            return

        documents = [
            {
                "exchange": tick.exchange,
                "symbol": tick.symbol,
                "timestamp": tick.timestamp,
                "price": tick.price,
                "volume": tick.volume,
                "trade_count": tick.trade_count,
            }
            for tick in batch
        ]
        if not documents:
            return

        operations = []
        for doc in documents:
            operations.append(
                (
                    {"exchange": doc["exchange"], "symbol": doc["symbol"], "timestamp": doc["timestamp"]},
                    {"$set": doc},
                )
            )

        await self._collection.bulk_write(
            [
                UpdateOne(filter=query, update=update, upsert=True)
                for query, update in operations
            ]
        )

    async def close(self) -> None:
        self._client.close()


from pymongo import UpdateOne  # isort:skip  # noqa: E402
