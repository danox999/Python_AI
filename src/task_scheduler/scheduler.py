"""Scheduling layer.

Holds the list of tasks and decides which ones are due for the current tick.
The scheduler does not know how a task is executed - that is the executor's
responsibility. Same scheduler shape is offered in sync and async variants.
"""

from __future__ import annotations

import asyncio
import datetime as dt
import logging
import time
from typing import Iterable, List, Mapping, Optional, Sequence

from task_scheduler.executor import AsyncTaskExecutor, ExecutionRecord, TaskExecutor
from task_scheduler.models import Task
from task_scheduler.registry import (
    StrategyRegistry,
    default_async_registry,
    default_sync_registry,
)
from task_scheduler.users import UserManager

logger = logging.getLogger(__name__)


def _now_hhmm() -> str:
    return dt.datetime.now().strftime("%H:%M")


def _coerce_now(now: Optional[str]) -> str:
    return now if now is not None else _now_hhmm()


class _BaseScheduler:
    def __init__(self, tasks: Iterable[Task] = ()) -> None:
        self._tasks: List[Task] = list(tasks)

    @property
    def tasks(self) -> Sequence[Task]:
        return tuple(self._tasks)

    def add_task(self, task: Task) -> None:
        self._tasks.append(task)

    def add_tasks(self, tasks: Iterable[Task]) -> None:
        for task in tasks:
            self.add_task(task)

    def due_tasks(self, now: Optional[str] = None) -> List[Task]:
        target = _coerce_now(now)
        return [task for task in self._tasks if task.time == target]


class Scheduler(_BaseScheduler):
    """Synchronous scheduler."""

    def __init__(
        self,
        executor: TaskExecutor,
        tasks: Iterable[Task] = (),
    ) -> None:
        super().__init__(tasks)
        self.executor = executor

    def tick(self, now: Optional[str] = None) -> List[ExecutionRecord]:
        due = self.due_tasks(now)
        if not due:
            logger.debug("No tasks due at %s", _coerce_now(now))
            return []
        logger.info("Dispatching %d task(s) due at %s", len(due), _coerce_now(now))
        return [self.executor.execute(task) for task in due]

    def run_forever(self, interval: float = 60.0, *, max_ticks: Optional[int] = None) -> None:
        """Poll loop. ``max_ticks`` is mostly here for tests."""
        count = 0
        while max_ticks is None or count < max_ticks:
            self.tick()
            count += 1
            time.sleep(interval)

    # ------------------------------------------------------------------
    # Config loading (Goal 2: configurable via dict input)
    # ------------------------------------------------------------------

    @classmethod
    def load_from_dict(
        cls,
        config: Mapping[str, object],
        *,
        registry: Optional[StrategyRegistry] = None,
    ) -> "Scheduler":
        users = UserManager.from_config(config.get("users", []))  # type: ignore[arg-type]
        tasks = [Task.from_dict(item) for item in config.get("tasks", [])]  # type: ignore[arg-type]
        executor = TaskExecutor(users, registry or default_sync_registry())
        return cls(executor, tasks)


class AsyncScheduler(_BaseScheduler):
    """Asynchronous scheduler that dispatches due tasks concurrently."""

    def __init__(
        self,
        executor: AsyncTaskExecutor,
        tasks: Iterable[Task] = (),
    ) -> None:
        super().__init__(tasks)
        self.executor = executor

    async def tick(self, now: Optional[str] = None) -> List[ExecutionRecord]:
        due = self.due_tasks(now)
        if not due:
            logger.debug("No tasks due at %s", _coerce_now(now))
            return []
        logger.info(
            "Dispatching %d task(s) due at %s (async)", len(due), _coerce_now(now)
        )
        coros = [self.executor.execute(task) for task in due]
        return list(await asyncio.gather(*coros))

    async def run_forever(
        self, interval: float = 60.0, *, max_ticks: Optional[int] = None
    ) -> None:
        count = 0
        while max_ticks is None or count < max_ticks:
            await self.tick()
            count += 1
            await asyncio.sleep(interval)

    @classmethod
    def load_from_dict(
        cls,
        config: Mapping[str, object],
        *,
        registry: Optional[StrategyRegistry] = None,
    ) -> "AsyncScheduler":
        users = UserManager.from_config(config.get("users", []))  # type: ignore[arg-type]
        tasks = [Task.from_dict(item) for item in config.get("tasks", [])]  # type: ignore[arg-type]
        executor = AsyncTaskExecutor(users, registry or default_async_registry())
        return cls(executor, tasks)


__all__ = ["AsyncScheduler", "Scheduler"]
