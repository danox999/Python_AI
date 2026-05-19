"""Centralised logging configuration.

A single helper so every entry point (CLI, tests, future services) configures
logging the same way. Importing modules just call ``logging.getLogger(__name__)``.
"""

from __future__ import annotations

import logging
from typing import Optional

_DEFAULT_FORMAT = "%(asctime)s [%(levelname)s] %(name)s: %(message)s"
_DEFAULT_DATEFMT = "%Y-%m-%d %H:%M:%S"


def setup_logging(
    level: int = logging.INFO,
    *,
    fmt: str = _DEFAULT_FORMAT,
    datefmt: str = _DEFAULT_DATEFMT,
    stream: Optional[object] = None,
) -> logging.Logger:
    """Configure the root logger idempotently and return it.

    Re-running this function does not stack handlers; the root's existing
    handlers are replaced so tests and the CLI can call it freely.
    """
    root = logging.getLogger()
    root.setLevel(level)

    for handler in list(root.handlers):
        root.removeHandler(handler)

    handler = logging.StreamHandler(stream) if stream is not None else logging.StreamHandler()
    handler.setLevel(level)
    handler.setFormatter(logging.Formatter(fmt=fmt, datefmt=datefmt))
    root.addHandler(handler)
    return root
