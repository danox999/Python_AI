"""User accounts and quota tracking.

Quota state lives here (not on tasks) so swapping the backing store for
Redis/DB later only requires replacing :class:`UserManager`, not the executor
or scheduler.
"""

from __future__ import annotations

import logging
import threading
from dataclasses import dataclass
from typing import Dict, Iterable, Iterator, Mapping

logger = logging.getLogger(__name__)


class QuotaExceededError(Exception):
    """Raised when a user has no remaining daily quota."""

    def __init__(self, user: str, quota: int) -> None:
        super().__init__(f"User {user!r} has exceeded daily quota of {quota}")
        self.user = user
        self.quota = quota


@dataclass(slots=True)
class User:
    name: str
    quota: int
    executed: int = 0

    def __post_init__(self) -> None:
        if not self.name:
            raise ValueError("user name must be non-empty")
        if self.quota < 0:
            raise ValueError("quota must be >= 0")
        if self.executed < 0:
            raise ValueError("executed must be >= 0")

    @property
    def remaining(self) -> int:
        return max(self.quota - self.executed, 0)


class UserManager:
    """In-memory user store with quota accounting.

    Thread-safe consume/can-consume so the sync executor can be wrapped in a
    thread pool later without surprises. ``asyncio`` tasks already run on a
    single thread, so this lock has negligible overhead there.
    """

    def __init__(self, users: Iterable[User] = ()) -> None:
        self._users: Dict[str, User] = {}
        self._lock = threading.Lock()
        for user in users:
            self.add(user)

    def add(self, user: User) -> None:
        if user.name in self._users:
            raise ValueError(f"user {user.name!r} already registered")
        self._users[user.name] = user

    def get(self, name: str) -> User:
        try:
            return self._users[name]
        except KeyError as exc:
            raise KeyError(f"unknown user {name!r}") from exc

    def can_consume(self, name: str) -> bool:
        return self.get(name).remaining > 0

    def consume(self, name: str) -> int:
        """Atomically reserve one quota slot.

        Returns the remaining quota after consumption. Raises
        :class:`QuotaExceededError` if no slots are left.
        """
        with self._lock:
            user = self.get(name)
            if user.remaining <= 0:
                raise QuotaExceededError(user.name, user.quota)
            user.executed += 1
            remaining = user.remaining
        logger.debug("Consumed quota for %s (remaining=%d)", name, remaining)
        return remaining

    def reset_daily(self) -> None:
        """Reset every user's executed counter back to zero."""
        with self._lock:
            for user in self._users.values():
                user.executed = 0
        logger.info("Daily quota counters reset for %d users", len(self._users))

    def __contains__(self, name: object) -> bool:
        return isinstance(name, str) and name in self._users

    def __iter__(self) -> Iterator[User]:
        return iter(self._users.values())

    def __len__(self) -> int:
        return len(self._users)

    @classmethod
    def from_config(cls, config: Iterable[Mapping[str, object]]) -> "UserManager":
        """Build a UserManager from a list of dicts (Goal 2: dict config)."""
        users = [
            User(
                name=str(entry["name"]),
                quota=int(entry.get("quota", 0)),  # type: ignore[arg-type]
                executed=int(entry.get("executed", 0)),  # type: ignore[arg-type]
            )
            for entry in config
        ]
        return cls(users)
