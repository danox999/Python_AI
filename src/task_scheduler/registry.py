"""Strategy registry.

Decoupling the lookup table from the executor keeps the executor closed to
modification when new actions are added (Open/Closed principle).
"""

from __future__ import annotations

import logging
from typing import Generic, Iterator, TypeVar

from task_scheduler.strategies import (
    ActionStrategy,
    AsyncActionStrategy,
    AsyncBackupStrategy,
    AsyncDeleteStrategy,
    AsyncSyncStrategy,
    BackupStrategy,
    DeleteStrategy,
    SyncStrategy,
)

logger = logging.getLogger(__name__)

S = TypeVar("S", ActionStrategy, AsyncActionStrategy)


class UnknownActionError(KeyError):
    """Raised when a task references an action that is not registered."""

    def __init__(self, action: str) -> None:
        super().__init__(action)
        self.action = action

    def __str__(self) -> str:  # pragma: no cover - cosmetic
        return f"No strategy registered for action {self.action!r}"


class StrategyRegistry(Generic[S]):
    """Generic registry shared by sync and async strategies."""

    def __init__(self) -> None:
        self._strategies: dict[str, S] = {}

    def register(self, strategy: S, *, replace: bool = False) -> None:
        name = strategy.name
        if not replace and name in self._strategies:
            raise ValueError(f"strategy {name!r} already registered")
        self._strategies[name] = strategy
        logger.debug("Registered strategy %r (%s)", name, type(strategy).__name__)

    def get(self, action: str) -> S:
        try:
            return self._strategies[action]
        except KeyError as exc:
            raise UnknownActionError(action) from exc

    def __contains__(self, action: object) -> bool:
        return isinstance(action, str) and action in self._strategies

    def __iter__(self) -> Iterator[S]:
        return iter(self._strategies.values())

    def __len__(self) -> int:
        return len(self._strategies)


def default_sync_registry() -> StrategyRegistry[ActionStrategy]:
    """Registry pre-populated with the built-in synchronous strategies."""
    registry: StrategyRegistry[ActionStrategy] = StrategyRegistry()
    registry.register(SyncStrategy())
    registry.register(BackupStrategy())
    registry.register(DeleteStrategy())
    return registry


def default_async_registry() -> StrategyRegistry[AsyncActionStrategy]:
    """Registry pre-populated with the built-in asynchronous strategies."""
    registry: StrategyRegistry[AsyncActionStrategy] = StrategyRegistry()
    registry.register(AsyncSyncStrategy())
    registry.register(AsyncBackupStrategy())
    registry.register(AsyncDeleteStrategy())
    return registry
