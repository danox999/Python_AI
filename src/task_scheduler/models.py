"""Domain models for the task scheduler."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Any, Mapping

_TIME_RE = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")


def _validate_time(value: str) -> None:
    if not isinstance(value, str) or not _TIME_RE.match(value):
        raise ValueError(f"time must match HH:MM (got {value!r})")


@dataclass(frozen=True, slots=True)
class Task:
    """A scheduled action for a given user.

    ``params`` carries arbitrary action-specific configuration (Goal 2:
    configurable via dictionary input) without forcing every strategy to add
    new dataclass fields.

    The instance is frozen so it is safe to share between concurrent async
    coroutines without defensive copies.
    """

    user: str
    time: str
    action: str
    target: str
    params: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.user:
            raise ValueError("user must be a non-empty string")
        if not self.action:
            raise ValueError("action must be a non-empty string")
        if not self.target:
            raise ValueError("target must be a non-empty string")
        _validate_time(self.time)

        params = dict(self.params) if self.params else {}
        object.__setattr__(self, "params", MappingProxyType(params))

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "Task":
        """Construct a Task from a plain mapping (e.g. parsed JSON/YAML)."""
        known = {"user", "time", "action", "target"}
        extra = {k: v for k, v in data.items() if k not in known and k != "params"}
        params = dict(data.get("params") or {})
        params.update(extra)
        return cls(
            user=data["user"],
            time=data["time"],
            action=data["action"],
            target=data["target"],
            params=params,
        )
