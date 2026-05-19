"""Action strategies.

Each task ``action`` (``sync``, ``backup``, ``delete``, ...) is implemented as
its own strategy class. The executor only knows about the abstract base, so
new actions can be added by writing a new subclass + registering it - no
changes to the executor or scheduler required.

Both synchronous and asynchronous variants are provided so callers can pick
the model that fits their workload.
"""

from __future__ import annotations

import abc
import asyncio
import logging
import time
from dataclasses import dataclass
from typing import Any, Mapping

from task_scheduler.models import Task


@dataclass(frozen=True, slots=True)
class StrategyResult:
    """Outcome returned by a strategy. Useful for tests + audit logs."""

    action: str
    target: str
    user: str
    detail: str
    params: Mapping[str, Any]


class ActionStrategy(abc.ABC):
    """Abstract base class for synchronous action handlers."""

    #: Action identifier, e.g. ``"sync"``. Subclasses must override.
    name: str = ""

    def __init__(self) -> None:
        if not self.name:
            raise ValueError(f"{type(self).__name__} must define a non-empty `name`")
        self.logger = logging.getLogger(f"task_scheduler.strategy.{self.name}")

    @abc.abstractmethod
    def execute(self, task: Task) -> StrategyResult:
        """Perform the action described by ``task`` and return a result."""


class AsyncActionStrategy(abc.ABC):
    """Abstract base class for asynchronous action handlers."""

    name: str = ""

    def __init__(self) -> None:
        if not self.name:
            raise ValueError(f"{type(self).__name__} must define a non-empty `name`")
        self.logger = logging.getLogger(f"task_scheduler.async_strategy.{self.name}")

    @abc.abstractmethod
    async def execute(self, task: Task) -> StrategyResult:
        ...


def _make_result(name: str, task: Task, detail: str) -> StrategyResult:
    return StrategyResult(
        action=name,
        target=task.target,
        user=task.user,
        detail=detail,
        params=task.params,
    )


# ---------------------------------------------------------------------------
# Synchronous concrete strategies
# ---------------------------------------------------------------------------


class SyncStrategy(ActionStrategy):
    name = "sync"

    def execute(self, task: Task) -> StrategyResult:
        self.logger.info("Synchronising %s for %s", task.target, task.user)
        return _make_result(self.name, task, f"synced {task.target}")


class BackupStrategy(ActionStrategy):
    name = "backup"

    def execute(self, task: Task) -> StrategyResult:
        compression = task.params.get("compression", "none")
        self.logger.info(
            "Backing up %s for %s (compression=%s)",
            task.target,
            task.user,
            compression,
        )
        return _make_result(
            self.name, task, f"backed up {task.target} (compression={compression})"
        )


class DeleteStrategy(ActionStrategy):
    name = "delete"

    def execute(self, task: Task) -> StrategyResult:
        force = bool(task.params.get("force", False))
        self.logger.info(
            "Deleting %s for %s (force=%s)", task.target, task.user, force
        )
        return _make_result(self.name, task, f"deleted {task.target} (force={force})")


# ---------------------------------------------------------------------------
# Asynchronous concrete strategies
# ---------------------------------------------------------------------------


class AsyncSyncStrategy(AsyncActionStrategy):
    name = "sync"

    async def execute(self, task: Task) -> StrategyResult:
        delay = float(task.params.get("delay", 0.05))
        self.logger.info("Async synchronising %s for %s", task.target, task.user)
        await asyncio.sleep(delay)
        return _make_result(self.name, task, f"synced {task.target}")


class AsyncBackupStrategy(AsyncActionStrategy):
    name = "backup"

    async def execute(self, task: Task) -> StrategyResult:
        delay = float(task.params.get("delay", 0.05))
        compression = task.params.get("compression", "none")
        self.logger.info(
            "Async backing up %s for %s (compression=%s)",
            task.target,
            task.user,
            compression,
        )
        await asyncio.sleep(delay)
        return _make_result(
            self.name, task, f"backed up {task.target} (compression={compression})"
        )


class AsyncDeleteStrategy(AsyncActionStrategy):
    name = "delete"

    async def execute(self, task: Task) -> StrategyResult:
        delay = float(task.params.get("delay", 0.05))
        force = bool(task.params.get("force", False))
        self.logger.info(
            "Async deleting %s for %s (force=%s)", task.target, task.user, force
        )
        await asyncio.sleep(delay)
        return _make_result(self.name, task, f"deleted {task.target} (force={force})")


# Convenience: keep a stable reference to ``time`` so tests can patch it.
_now = time.monotonic
