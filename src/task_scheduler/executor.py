"""Task executors.

The executor is the glue between quota tracking, the strategy registry, and
logging. It owns no domain state of its own - everything is injected, which
makes it trivial to unit-test in isolation.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Optional

from task_scheduler.models import Task
from task_scheduler.registry import StrategyRegistry, UnknownActionError
from task_scheduler.strategies import (
    ActionStrategy,
    AsyncActionStrategy,
    StrategyResult,
)
from task_scheduler.users import QuotaExceededError, UserManager


@dataclass(frozen=True, slots=True)
class ExecutionRecord:
    """Outcome of one ``execute`` call. Returned for inspection/tests."""

    task: Task
    status: str  # "ok" | "quota_exceeded" | "unknown_action" | "error"
    detail: str
    result: Optional[StrategyResult] = None

    @property
    def ok(self) -> bool:
        return self.status == "ok"


class _BaseExecutor:
    """Shared bits between sync and async executors."""

    def __init__(
        self,
        users: UserManager,
        registry: StrategyRegistry,
        *,
        logger: Optional[logging.Logger] = None,
    ) -> None:
        self.users = users
        self.registry = registry
        self.logger = logger or logging.getLogger(type(self).__module__)

    def _pre_check(self, task: Task) -> Optional[ExecutionRecord]:
        if task.user not in self.users:
            self.logger.error("Task references unknown user %r", task.user)
            return ExecutionRecord(task, "error", f"unknown user {task.user!r}")
        if not self.users.can_consume(task.user):
            self.logger.warning(
                "Skipping %s/%s for %s: quota exceeded",
                task.action,
                task.target,
                task.user,
            )
            return ExecutionRecord(task, "quota_exceeded", "quota exceeded")
        if task.action not in self.registry:
            self.logger.error(
                "No strategy registered for action %r (task target=%s)",
                task.action,
                task.target,
            )
            return ExecutionRecord(
                task, "unknown_action", f"no strategy for {task.action!r}"
            )
        return None


class TaskExecutor(_BaseExecutor):
    """Synchronous executor."""

    registry: StrategyRegistry[ActionStrategy]

    def execute(self, task: Task) -> ExecutionRecord:
        pre = self._pre_check(task)
        if pre is not None:
            return pre

        strategy = self.registry.get(task.action)
        try:
            result = strategy.execute(task)
        except Exception as exc:  # noqa: BLE001 - logged + reported
            self.logger.exception(
                "Strategy %r failed for %s on %s", task.action, task.user, task.target
            )
            return ExecutionRecord(task, "error", str(exc))

        try:
            self.users.consume(task.user)
        except QuotaExceededError as exc:
            self.logger.warning(
                "Race: quota exhausted after running %s for %s", task.action, task.user
            )
            return ExecutionRecord(task, "quota_exceeded", str(exc), result=result)

        self.logger.info(
            "Executed %s on %s for %s: %s",
            task.action,
            task.target,
            task.user,
            result.detail,
        )
        return ExecutionRecord(task, "ok", result.detail, result=result)


class AsyncTaskExecutor(_BaseExecutor):
    """Asynchronous executor."""

    registry: StrategyRegistry[AsyncActionStrategy]

    async def execute(self, task: Task) -> ExecutionRecord:
        pre = self._pre_check(task)
        if pre is not None:
            return pre

        strategy = self.registry.get(task.action)
        try:
            result = await strategy.execute(task)
        except Exception as exc:  # noqa: BLE001 - logged + reported
            self.logger.exception(
                "Async strategy %r failed for %s on %s",
                task.action,
                task.user,
                task.target,
            )
            return ExecutionRecord(task, "error", str(exc))

        try:
            self.users.consume(task.user)
        except QuotaExceededError as exc:
            self.logger.warning(
                "Race: quota exhausted after running %s for %s", task.action, task.user
            )
            return ExecutionRecord(task, "quota_exceeded", str(exc), result=result)

        self.logger.info(
            "Executed %s on %s for %s: %s",
            task.action,
            task.target,
            task.user,
            result.detail,
        )
        return ExecutionRecord(task, "ok", result.detail, result=result)


__all__ = [
    "AsyncTaskExecutor",
    "ExecutionRecord",
    "TaskExecutor",
    "UnknownActionError",
]
