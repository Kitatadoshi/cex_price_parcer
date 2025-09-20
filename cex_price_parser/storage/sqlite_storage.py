"""SQLite storage backend."""

from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Iterable

import aiosqlite

from ..models import SecondTick
from .base import BaseStorage, require_non_empty


class SQLiteStorage(BaseStorage):
    """Persist ticks into a SQLite database."""

    def __init__(self, database: str | Path) -> None:
        self._database = str(database)
        self._conn: aiosqlite.Connection | None = None
        self._init_lock = asyncio.Lock()

    async def _ensure_connection(self) -> aiosqlite.Connection:
        async with self._init_lock:
            if self._conn is None:
                self._conn = await aiosqlite.connect(self._database)
                await self._conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS ticks (
                        exchange TEXT NOT NULL,
                        symbol TEXT NOT NULL,
                        timestamp INTEGER NOT NULL,
                        price REAL NOT NULL,
                        volume REAL NOT NULL,
                        trade_count INTEGER NOT NULL,
                        PRIMARY KEY (exchange, symbol, timestamp)
                    )
                    """
                )
                await self._conn.commit()
        assert self._conn is not None
        return self._conn

    async def save_ticks(self, ticks: Iterable[SecondTick]) -> None:
        batch = require_non_empty(ticks)
        if not batch:
            return

        conn = await self._ensure_connection()
        await conn.executemany(
            """
            INSERT INTO ticks(exchange, symbol, timestamp, price, volume, trade_count)
            VALUES(?, ?, ?, ?, ?, ?)
            ON CONFLICT(exchange, symbol, timestamp) DO UPDATE SET
                price=excluded.price,
                volume=excluded.volume,
                trade_count=excluded.trade_count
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
        await conn.commit()

    async def close(self) -> None:
        if self._conn is not None:
            await self._conn.close()
            self._conn = None
