import asyncio
import time

import pytest

from task_scheduler.models import Task
from task_scheduler.scheduler import AsyncScheduler


CONFIG = {
    "users": [
        {"name": "alice", "quota": 5},
        {"name": "bob", "quota": 5},
    ],
    "tasks": [
        {
            "user": "alice",
            "time": "12:00",
            "action": "sync",
            "target": "/data/x",
            "params": {"delay": 0.2},
        },
        {
            "user": "bob",
            "time": "12:00",
            "action": "backup",
            "target": "/srv/y",
            "params": {"delay": 0.2},
        },
        {
            "user": "alice",
            "time": "12:00",
            "action": "delete",
            "target": "/tmp/z",
            "params": {"delay": 0.2},
        },
    ],
}


async def test_async_tick_runs_due_tasks_concurrently():
    scheduler = AsyncScheduler.load_from_dict(CONFIG)
    start = time.perf_counter()
    records = await scheduler.tick("12:00")
    elapsed = time.perf_counter() - start

    assert len(records) == 3
    assert all(r.ok for r in records)
    # Three tasks at 0.2s each would take ~0.6s sequentially; concurrent should
    # finish well below that. Allow generous headroom for slow CI.
    assert elapsed < 0.5, f"async tick was not concurrent (elapsed={elapsed:.3f}s)"


async def test_async_quota_still_enforced():
    config = {
        "users": [{"name": "alice", "quota": 1}],
        "tasks": [
            {
                "user": "alice",
                "time": "12:00",
                "action": "sync",
                "target": "/data/x",
                "params": {"delay": 0.01},
            },
            {
                "user": "alice",
                "time": "12:00",
                "action": "delete",
                "target": "/tmp/z",
                "params": {"delay": 0.01},
            },
        ],
    }
    scheduler = AsyncScheduler.load_from_dict(config)
    records = await scheduler.tick("12:00")
    statuses = sorted(r.status for r in records)
    assert statuses == ["ok", "quota_exceeded"]


async def test_async_tick_filters_by_time():
    scheduler = AsyncScheduler.load_from_dict(CONFIG)
    records = await scheduler.tick("00:00")
    assert records == []
