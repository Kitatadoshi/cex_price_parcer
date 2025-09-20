"""PostgreSQL storage backend using asyncpg."""

from __future__ import annotations

from typing import Iterable

import asyncpg

from ..models import SecondTick
from .base import BaseStorage, require_non_empty


class PostgresStorage(BaseStorage):
    """Persist ticks into a PostgreSQL table."""

    def __init__(self, dsn: str, schema: str = "public", table: str = "ticks") -> None:
        self._dsn = dsn
        self._schema = schema
        self._table = table
        self._pool: asyncpg.Pool | None = None

    async def _ensure_pool(self) -> asyncpg.Pool:
        if self._pool is None:
            self._pool = await asyncpg.create_pool(self._dsn)
            async with self._pool.acquire() as conn:
                await conn.execute(
                    f"""
                    CREATE TABLE IF NOT EXISTS {self._schema}.{self._table} (
                        exchange TEXT NOT NULL,
                        symbol TEXT NOT NULL,
                        timestamp BIGINT NOT NULL,
                        price DOUBLE PRECISION NOT NULL,
                        volume DOUBLE PRECISION NOT NULL,
                        trade_count INTEGER NOT NULL,
                        PRIMARY KEY (exchange, symbol, timestamp)
                    )
                    """
                )
        return self._pool

    async def save_ticks(self, ticks: Iterable[SecondTick]) -> None:
        batch = require_non_empty(ticks)
        if not batch:
            return

        pool = await self._ensure_pool()
        async with pool.acquire() as conn:
            await conn.executemany(
                f"""
                INSERT INTO {self._schema}.{self._table}
                    (exchange, symbol, timestamp, price, volume, trade_count)
                VALUES($1, $2, $3, $4, $5, $6)
                ON CONFLICT(exchange, symbol, timestamp) DO UPDATE SET
                    price = EXCLUDED.price,
                    volume = EXCLUDED.volume,
                    trade_count = EXCLUDED.trade_count
                """,
                [
                    (
                        tick.exchange,
                        tick.symbol,
                        tick.timestamp,
                        tick.price,
                        tick.volume,
                        tick.trade_count,
                    )
                    for tick in batch
                ],
            )

    async def close(self) -> None:
        if self._pool is not None:
            await self._pool.close()
            self._pool = None
