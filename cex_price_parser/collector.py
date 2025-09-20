"""Asynchronous orchestrator to gather ticks from multiple exchanges."""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass, field
from typing import Any, Iterable

from ccxt.base.errors import NetworkError

from .exchange_client import ExchangeClient
from .models import aggregate_trades_to_second_ticks, ensure_unique_ticks
from .storage import BaseStorage

logger = logging.getLogger(__name__)


@dataclass(slots=True)
class ExchangeConfig:
    """Configuration for monitoring an exchange."""

    exchange_id: str
    symbols: list[str]
    params: dict[str, Any] = field(default_factory=dict)
    enable_rate_limit: bool = True
    fetch_limit: int | None = None


class TickCollector:
    """Coordinate fetching trades and persisting them as second ticks."""

    def __init__(self, storage: BaseStorage, poll_interval: float = 1.0) -> None:
        self._storage = storage
        self._poll_interval = poll_interval
        self._tasks: set[asyncio.Task[None]] = set()
        self._stop_event = asyncio.Event()

    async def run(self, configs: Iterable[ExchangeConfig]) -> None:
        configs = list(configs)
        clients = [
            ExchangeClient(
                config.exchange_id,
                symbols=config.symbols,
                enable_rate_limit=config.enable_rate_limit,
                **config.params,
            )
            for config in configs
        ]

        try:
            for client, config in zip(clients, configs, strict=False):
                for symbol in config.symbols:
                    task = asyncio.create_task(self._poll_symbol(client, symbol, config.fetch_limit))
                    self._tasks.add(task)
                    task.add_done_callback(self._tasks.discard)
            await self._stop_event.wait()
        finally:
            tasks = list(self._tasks)
            for task in tasks:
                task.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)
            for client in clients:
                await client.close()

    def request_stop(self) -> None:
        self._stop_event.set()

    async def _poll_symbol(self, client: ExchangeClient, symbol: str, limit: int | None) -> None:
        since: int | None = None
        while not self._stop_event.is_set():
            try:
                trades = await client.fetch_trades(symbol, since=since, limit=limit)
            except NetworkError as exc:
                logger.warning("Network error while fetching trades from %s %s: %s", client.exchange_id, symbol, exc)
                await asyncio.sleep(self._poll_interval)
                continue
            except Exception:  # noqa: BLE001
                logger.exception("Unexpected error while fetching trades from %s %s", client.exchange_id, symbol)
                await asyncio.sleep(self._poll_interval)
                continue

            if trades:
                last_ts = trades[-1].get("timestamp")
                if last_ts is not None:
                    since = int(last_ts) + 1
                ticks = aggregate_trades_to_second_ticks(trades, exchange=client.exchange_id, symbol=symbol)
                if ticks:
                    unique_ticks = ensure_unique_ticks(ticks)
                    await self._storage.save_ticks(unique_ticks)

            await asyncio.sleep(self._poll_interval)
