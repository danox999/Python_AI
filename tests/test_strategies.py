import logging

import pytest

from task_scheduler.models import Task
from task_scheduler.registry import (
    StrategyRegistry,
    UnknownActionError,
    default_async_registry,
    default_sync_registry,
)
from task_scheduler.strategies import (
    ActionStrategy,
    BackupStrategy,
    DeleteStrategy,
    SyncStrategy,
)


def _task(action: str, **params) -> Task:
    return Task(user="alice", time="12:00", action=action, target="/data/x", params=params)


def test_sync_strategy_returns_result_and_logs(caplog):
    strategy = SyncStrategy()
    with caplog.at_level(logging.INFO, logger="task_scheduler.strategy.sync"):
        result = strategy.execute(_task("sync"))
    assert result.action == "sync"
    assert result.target == "/data/x"
    assert "synced /data/x" in result.detail
    assert any("Synchronising" in rec.message for rec in caplog.records)


def test_backup_strategy_uses_params():
    strategy = BackupStrategy()
    result = strategy.execute(_task("backup", compression="gzip"))
    assert "compression=gzip" in result.detail


def test_delete_strategy_default_force_false():
    strategy = DeleteStrategy()
    result = strategy.execute(_task("delete"))
    assert "force=False" in result.detail


def test_registry_lookup_and_unknown_action():
    registry = default_sync_registry()
    assert "sync" in registry
    assert isinstance(registry.get("backup"), ActionStrategy)
    with pytest.raises(UnknownActionError):
        registry.get("ghost")


def test_registry_register_duplicate_rejected_without_replace():
    registry: StrategyRegistry[ActionStrategy] = StrategyRegistry()
    registry.register(SyncStrategy())
    with pytest.raises(ValueError):
        registry.register(SyncStrategy())
    registry.register(SyncStrategy(), replace=True)


def test_strategy_must_define_name():
    class Nameless(ActionStrategy):
        def execute(self, task):  # pragma: no cover - constructor fails first
            return None  # type: ignore[return-value]

    with pytest.raises(ValueError):
        Nameless()


def test_default_async_registry_contains_three_actions():
    registry = default_async_registry()
    assert {s.name for s in registry} == {"sync", "backup", "delete"}
