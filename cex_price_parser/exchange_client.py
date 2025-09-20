"""Exchange client abstraction built on top of ccxt."""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Sequence
from typing import Any

import ccxt.async_support as ccxt

from .models import aggregate_trades_to_second_ticks

logger = logging.getLogger(__name__)


class ExchangeClient:
    """Wrapper around a ccxt exchange instance that fetches trades asynchronously."""

    def __init__(self, exchange_id: str, *, symbols: Sequence[str], enable_rate_limit: bool = True, **exchange_params: Any) -> None:
        if not hasattr(ccxt, exchange_id):
            raise ValueError(f"Unsupported exchange: {exchange_id}")
        exchange_class = getattr(ccxt, exchange_id)
        self.exchange: ccxt.Exchange = exchange_class({"enableRateLimit": enable_rate_limit, **exchange_params})
        self.exchange_id = exchange_id
        self.symbols = list(symbols)
        self._locks = {symbol: asyncio.Lock() for symbol in self.symbols}

    async def fetch_trades(self, symbol: str, since: int | None = None, limit: int | None = None) -> list[dict[str, Any]]:
        async with self._locks[symbol]:
            return await self.exchange.fetch_trades(symbol, since=since, limit=limit)

    async def fetch_second_ticks(
        self,
        symbol: str,
        *,
        since: int | None = None,
        limit: int | None = None,
    ) -> list["SecondTick"]:
        from .models import SecondTick  # imported lazily to avoid circular imports

        trades = await self.fetch_trades(symbol, since=since, limit=limit)
        return aggregate_trades_to_second_ticks(trades, exchange=self.exchange_id, symbol=symbol)

    async def close(self) -> None:
        await self.exchange.close()
