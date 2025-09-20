"""Data models for the CEX second-tick collector."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Iterable, Sequence


@dataclass(slots=True)
class Trade:
    """Simplified representation of a trade returned by ccxt."""

    exchange: str
    symbol: str
    timestamp: int  # milliseconds since epoch
    price: float
    amount: float
    info: dict[str, Any]


@dataclass(slots=True)
class SecondTick:
    """Aggregated trade information for a single second."""

    exchange: str
    symbol: str
    timestamp: int  # milliseconds since epoch, rounded down to the second
    price: float
    volume: float
    trade_count: int

    @property
    def iso_timestamp(self) -> str:
        """Return an ISO8601 representation of the tick timestamp."""

        return datetime.fromtimestamp(self.timestamp / 1000, tz=timezone.utc).isoformat()


def aggregate_trades_to_second_ticks(trades: Sequence[dict[str, Any]], *, exchange: str, symbol: str) -> list[SecondTick]:
    """Aggregate a sequence of ccxt trades into second-level ticks.

    Parameters
    ----------
    trades:
        Sequence of trades as dictionaries returned by ccxt.
    exchange:
        Identifier of the exchange that produced the trades.
    symbol:
        Trading pair symbol, e.g. ``"BTC/USDT"``.
    """

    buckets: dict[int, dict[str, Any]] = {}
    for trade in trades:
        timestamp = trade.get("timestamp")
        price = trade.get("price")
        amount = trade.get("amount")
        if timestamp is None or price is None or amount is None:
            continue

        second_bucket = (int(timestamp) // 1000) * 1000
        bucket = buckets.setdefault(
            second_bucket,
            {"volume": 0.0, "trade_count": 0, "price": float(price)},
        )
        bucket["volume"] += float(amount)
        bucket["trade_count"] += 1
        # use the most recent trade price for the second
        bucket["price"] = float(price)

    ticks = [
        SecondTick(
            exchange=exchange,
            symbol=symbol,
            timestamp=second,
            price=data["price"],
            volume=data["volume"],
            trade_count=data["trade_count"],
        )
        for second, data in sorted(buckets.items())
    ]
    return ticks


def ensure_unique_ticks(ticks: Iterable[SecondTick]) -> list[SecondTick]:
    """Deduplicate ticks by timestamp while keeping the last observation."""

    unique: dict[tuple[str, str, int], SecondTick] = {}
    for tick in ticks:
        unique[(tick.exchange, tick.symbol, tick.timestamp)] = tick
    return [unique[key] for key in sorted(unique.keys())]
