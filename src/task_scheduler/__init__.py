"""Task Scheduler package.

Public surface re-exports the most commonly used classes so callers can do::

    from task_scheduler import Scheduler, TaskExecutor, UserManager
"""

from task_scheduler.executor import AsyncTaskExecutor, TaskExecutor
from task_scheduler.logging_config import setup_logging
from task_scheduler.models import Task
from task_scheduler.registry import StrategyRegistry
from task_scheduler.scheduler import AsyncScheduler, Scheduler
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
from task_scheduler.users import QuotaExceededError, User, UserManager

__all__ = [
    "ActionStrategy",
    "AsyncActionStrategy",
    "AsyncBackupStrategy",
    "AsyncDeleteStrategy",
    "AsyncScheduler",
    "AsyncSyncStrategy",
    "AsyncTaskExecutor",
    "BackupStrategy",
    "DeleteStrategy",
    "QuotaExceededError",
    "Scheduler",
    "StrategyRegistry",
    "SyncStrategy",
    "Task",
    "TaskExecutor",
    "User",
    "UserManager",
    "setup_logging",
]
