import logging

from task_scheduler.executor import TaskExecutor
from task_scheduler.models import Task
from task_scheduler.registry import default_sync_registry
from task_scheduler.users import User, UserManager


def _executor(quota: int = 1):
    users = UserManager([User("alice", quota)])
    return TaskExecutor(users, default_sync_registry()), users


def test_execute_happy_path_consumes_quota(caplog):
    executor, users = _executor(quota=2)
    task = Task(user="alice", time="12:00", action="sync", target="/data/x")
    with caplog.at_level(logging.INFO, logger="task_scheduler.executor"):
        record = executor.execute(task)
    assert record.ok
    assert record.status == "ok"
    assert users.get("alice").executed == 1


def test_execute_skips_when_quota_exhausted(caplog):
    executor, users = _executor(quota=1)
    task = Task(user="alice", time="12:00", action="sync", target="/data/x")
    executor.execute(task)
    with caplog.at_level(logging.WARNING):
        record = executor.execute(task)
    assert record.status == "quota_exceeded"
    assert users.get("alice").executed == 1
    assert any("quota exceeded" in r.message.lower() for r in caplog.records)


def test_execute_reports_unknown_action():
    executor, _ = _executor(quota=2)
    task = Task(user="alice", time="12:00", action="ghost", target="/data/x")
    record = executor.execute(task)
    assert record.status == "unknown_action"


def test_execute_reports_unknown_user():
    executor, _ = _executor(quota=1)
    task = Task(user="ghost", time="12:00", action="sync", target="/data/x")
    record = executor.execute(task)
    assert record.status == "error"
    assert "unknown user" in record.detail


def test_strategy_is_called_once(monkeypatch):
    executor, _ = _executor(quota=2)
    calls = []

    real_strategy = executor.registry.get("sync")
    original_execute = real_strategy.execute

    def wrapper(task):
        calls.append(task)
        return original_execute(task)

    monkeypatch.setattr(real_strategy, "execute", wrapper)

    task = Task(user="alice", time="12:00", action="sync", target="/data/x")
    executor.execute(task)
    assert len(calls) == 1
