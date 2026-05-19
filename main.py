"""Demo entrypoint mirroring the original snippet in ``req.txt``.

Run synchronously::

    python main.py

Run with the async scheduler::

    python main.py --async
"""

from __future__ import annotations

import argparse
import asyncio
import logging
import sys
from pathlib import Path

# Allow ``python main.py`` to work without installing the package.
SRC_DIR = Path(__file__).resolve().parent / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from task_scheduler import AsyncScheduler, Scheduler, setup_logging  # noqa: E402

logger = logging.getLogger("task_scheduler.main")

DEMO_CONFIG = {
    "users": [
        {"name": "alice", "quota": 3, "executed": 0},
        {"name": "bob", "quota": 5, "executed": 0},
    ],
    "tasks": [
        {"user": "alice", "time": "12:00", "action": "sync", "target": "/data/x"},
        {
            "user": "bob",
            "time": "12:00",
            "action": "backup",
            "target": "/srv/y",
            "params": {"compression": "gzip"},
        },
        {
            "user": "alice",
            "time": "12:00",
            "action": "delete",
            "target": "/tmp/z",
            "params": {"force": True},
        },
    ],
}

# The original script used the current wall-clock time. For a deterministic
# demo we force the scheduler tick to "12:00" so the sample tasks always fire.
DEMO_NOW = "12:00"


def run_sync() -> None:
    scheduler = Scheduler.load_from_dict(DEMO_CONFIG)
    logger.info("--- sync scheduler tick (now=%s) ---", DEMO_NOW)
    records = scheduler.tick(DEMO_NOW)
    _summarise(records)


async def run_async() -> None:
    scheduler = AsyncScheduler.load_from_dict(DEMO_CONFIG)
    logger.info("--- async scheduler tick (now=%s) ---", DEMO_NOW)
    records = await scheduler.tick(DEMO_NOW)
    _summarise(records)


def _summarise(records) -> None:
    for record in records:
        logger.info(
            "result: user=%s action=%s status=%s detail=%s",
            record.task.user,
            record.task.action,
            record.status,
            record.detail,
        )


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Task scheduler demo")
    parser.add_argument(
        "--async",
        dest="use_async",
        action="store_true",
        help="run the async scheduler instead of the sync one",
    )
    parser.add_argument(
        "--log-level",
        default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    setup_logging(level=getattr(logging, args.log_level))
    if args.use_async:
        asyncio.run(run_async())
    else:
        run_sync()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
