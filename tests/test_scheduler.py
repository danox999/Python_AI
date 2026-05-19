from task_scheduler.models import Task
from task_scheduler.scheduler import Scheduler


CONFIG = {
    "users": [
        {"name": "alice", "quota": 2},
        {"name": "bob", "quota": 5},
    ],
    "tasks": [
        {"user": "alice", "time": "12:00", "action": "sync", "target": "/data/x"},
        {"user": "alice", "time": "12:00", "action": "delete", "target": "/tmp/z"},
        {"user": "alice", "time": "12:00", "action": "backup", "target": "/data/y"},
        {"user": "bob", "time": "13:00", "action": "backup", "target": "/srv/y"},
    ],
}


def test_load_from_dict_parses_users_and_tasks():
    scheduler = Scheduler.load_from_dict(CONFIG)
    assert len(scheduler.tasks) == 4
    assert "alice" in scheduler.executor.users


def test_tick_only_runs_due_tasks():
    scheduler = Scheduler.load_from_dict(CONFIG)
    records = scheduler.tick("12:00")
    assert len(records) == 3
    assert all(r.task.time == "12:00" for r in records)


def test_quota_caps_total_executions_per_user():
    scheduler = Scheduler.load_from_dict(CONFIG)
    records = scheduler.tick("12:00")
    statuses = [r.status for r in records]
    # alice has 3 due tasks but quota=2 -> first two ok, third quota_exceeded
    assert statuses.count("ok") == 2
    assert statuses.count("quota_exceeded") == 1


def test_tick_returns_empty_when_no_tasks_due():
    scheduler = Scheduler.load_from_dict(CONFIG)
    assert scheduler.tick("23:59") == []


def test_add_task_appends_and_tick_picks_it_up():
    scheduler = Scheduler.load_from_dict(
        {"users": [{"name": "alice", "quota": 5}], "tasks": []}
    )
    scheduler.add_task(
        Task(user="alice", time="09:00", action="sync", target="/data/x")
    )
    records = scheduler.tick("09:00")
    assert len(records) == 1
    assert records[0].ok
