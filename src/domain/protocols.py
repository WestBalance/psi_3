"""Segregated Protocol abstractions for Dependency Inversion across layers."""

from __future__ import annotations

from datetime import date, datetime
from typing import Protocol

from src.domain.models import CacheEnvelope, RateSnapshot


class RatesHttpClientProtocol(Protocol):
    """Fetches raw official exchange rate XML bytes for a requested calendar date."""

    def fetch_rates_xml(self, target_date: date, timeout_seconds: float | None = None) -> bytes:
        """Return XML payload bytes or raise NetworkUnavailableError / NoPublishedRatesError."""


class XmlRatesParserProtocol(Protocol):
    """Parses and validates BNM XML payloads into a normalized RateSnapshot."""

    def parse_rates(
        self,
        raw_xml: bytes,
        requested_date: date,
        fetched_at: datetime,
    ) -> RateSnapshot:
        """Parse XML bytes into a validated RateSnapshot or raise InvalidSourceResponseError."""


class RateCacheProtocol(Protocol):
    """Reads and atomically persists validated local exchange rate snapshots."""

    def load(self) -> CacheEnvelope | None:
        """Return validated CacheEnvelope, None if absent, or raise CacheCorruptedError."""

    def save(self, envelope: CacheEnvelope) -> None:
        """Atomically persist a validated CacheEnvelope."""


class ClockProtocol(Protocol):
    """Provides current local calendar date and timestamp for testability."""

    def today(self) -> date:
        """Return current calendar date."""

    def now(self) -> datetime:
        """Return current local timestamp."""

    def monotonic(self) -> float:
        """Return monotonic seconds for bounded operation budgets."""


class LoggerProtocol(Protocol):
    """Minimal logging abstraction for application and infrastructure diagnostics."""

    def info(self, message: str) -> None:
        """Log informational event."""

    def warning(self, message: str) -> None:
        """Log warning event."""

    def error(self, message: str) -> None:
        """Log error event."""
