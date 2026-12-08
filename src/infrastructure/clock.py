"""System clock and standard logging implementations."""

from __future__ import annotations

import logging
import time
from datetime import date, datetime


class SystemClock:
    """Production ClockProtocol implementation backed by local system time."""

    def today(self) -> date:
        """Return current local calendar date."""
        return date.today()

    def now(self) -> datetime:
        """Return current local datetime."""
        return datetime.now()

    def monotonic(self) -> float:
        """Return monotonic clock seconds."""
        return time.monotonic()


class StdLogger:
    """Production LoggerProtocol implementation backed by Python logging."""

    def __init__(self, name: str = "currencyflow") -> None:
        self._logger = logging.getLogger(name)

    def info(self, message: str) -> None:
        self._logger.info(message)

    def warning(self, message: str) -> None:
        self._logger.warning(message)

    def error(self, message: str) -> None:
        self._logger.error(message)
