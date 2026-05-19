# Task Scheduler (AI-Assisted Refactor)

Modular refactor of the procedural script in [req.txt](req.txt) into a
strategy-based task scheduler with per-user quota limits, structured logging,
and both synchronous and asynchronous execution modes.

## Project Layout

```
.
├── main.py                       # Demo entrypoint (sync + --async flag)
├── requirements.txt              # pytest + pytest-asyncio
├── src/task_scheduler/
│   ├── logging_config.py         # setup_logging() helper
│   ├── models.py                 # Task dataclass
│   ├── users.py                  # User, UserManager, QuotaExceededError
│   ├── strategies.py             # ActionStrategy + Sync/Backup/Delete (sync & async)
│   ├── registry.py               # StrategyRegistry (pluggable lookup)
│   ├── executor.py               # TaskExecutor, AsyncTaskExecutor
│   └── scheduler.py              # Scheduler, AsyncScheduler (+ load_from_dict)
└── tests/
    ├── test_users.py
    ├── test_strategies.py
    ├── test_executor.py
    ├── test_scheduler.py
    └── test_async.py
```

## Architecture

```
Config dict ──► Scheduler.load_from_dict ──► UserManager + List[Task]
                                                       │
                          Scheduler.tick("12:00") ─────┤
                                                       ▼
                                       TaskExecutor.execute(task)
                                                       │
                            ┌──────────────────────────┤
                            ▼                          ▼
                quota check (UserManager)    StrategyRegistry.get(action)
                            │                          │
                            └────────► strategy.execute(task) ──► logger
```

The async variant mirrors the same flow but dispatches due tasks concurrently
via `asyncio.gather` against `AsyncActionStrategy` implementations.

## Installation

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows
pip install -r requirements.txt
```

## Run the Demo

Synchronous mode (forces `now = "12:00"` to match the sample data):

```bash
python main.py
```

Asynchronous mode:

```bash
python main.py --async
```

## Run Tests

```bash
pytest
```

## Design Notes

- **Strategy pattern + registry** keeps the executor closed to modification:
  registering a new action handler does not require touching `TaskExecutor`.
- **`Task` is a frozen dataclass** so it is safe to share between concurrent
  async coroutines.
- **Quota state lives in `UserManager`**, decoupled from tasks. Swapping the
  in-memory store for Redis/DB later requires only a new `UserManager`
  implementation.
- **All output goes through `logging`** (no `print`), so log routing/levels
  are controlled in one place via `setup_logging()`.
- **Configuration is plain dict input**, so configs can come from JSON, YAML,
  or any other source without changing the scheduler.
