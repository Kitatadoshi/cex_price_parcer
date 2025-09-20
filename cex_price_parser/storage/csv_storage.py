"""CSV storage backend."""

from __future__ import annotations

import asyncio
import csv
import os
from pathlib import Path
from typing import Iterable

from ..models import SecondTick
from .base import BaseStorage, require_non_empty


class CSVStorage(BaseStorage):
    """Persist ticks to CSV files, one per trading pair."""

    def __init__(self, directory: os.PathLike[str] | str) -> None:
        self._directory = Path(directory)
        self._directory.mkdir(parents=True, exist_ok=True)

    async def save_ticks(self, ticks: Iterable[SecondTick]) -> None:
        batch = require_non_empty(ticks)
        if not batch:
            return

        await self._write_ticks(batch)

    async def _write_ticks(self, ticks: list[SecondTick]) -> None:
        await asyncio.to_thread(self._write_ticks_sync, ticks)

    def _write_ticks_sync(self, ticks: list[SecondTick]) -> None:
        if not ticks:
            return

        file_path = self._directory / f"{self._file_stem(ticks[0])}.csv"
        file_exists = file_path.exists()
        with file_path.open("a", newline="") as csv_file:
            writer = csv.DictWriter(
                csv_file,
                fieldnames=[
                    "exchange",
                    "symbol",
                    "timestamp",
                    "iso_timestamp",
                    "price",
                    "volume",
                    "trade_count",
                ],
            )
            if not file_exists:
                writer.writeheader()
            for tick in ticks:
                writer.writerow(
                    {
                        "exchange": tick.exchange,
                        "symbol": tick.symbol,
                        "timestamp": tick.timestamp,
                        "iso_timestamp": tick.iso_timestamp,
                        "price": tick.price,
                        "volume": tick.volume,
                        "trade_count": tick.trade_count,
                    }
                )

    def _file_stem(self, tick: SecondTick) -> str:
        symbol = tick.symbol.replace("/", "-").replace(":", "_")
        return f"{tick.exchange}_{symbol}"
