"""Base interfaces for storage backends."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Iterable

from ..models import SecondTick


class BaseStorage(ABC):
    """Abstract base class for storage implementations."""

    @abstractmethod
    async def save_ticks(self, ticks: Iterable[SecondTick]) -> None:
        """Persist a batch of ticks."""

    async def close(self) -> None:
        """Release any resources held by the storage backend."""


def require_non_empty(iterable: Iterable[SecondTick]) -> list[SecondTick]:
    """Ensure the iterable yields at least one tick."""

    if isinstance(iterable, list):
        return iterable
    return list(iterable)
