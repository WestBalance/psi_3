"""Application DTOs and source state machine definitions."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from enum import StrEnum

from src.domain.models import BNM_SOURCE_NAME, RateSnapshot


class SourceStatus(StrEnum):
    """Lifecycle states of the exchange rate data source."""

    IDLE = "idle"
    LOADING = "loading"
    READY = "ready"
    CACHE_AVAILABLE = "cache_available"
    ERROR = "error"


class FreshnessKind(StrEnum):
    """Explicit freshness classification of the active rate snapshot."""

    NONE = "none"
    CURRENT = "current"
    PREVIOUS_DAY_FALLBACK = "fallback"
    CACHED = "cache"


_ALLOWED_TRANSITIONS: dict[SourceStatus, frozenset[SourceStatus]] = {
    SourceStatus.IDLE: frozenset({SourceStatus.LOADING}),
    SourceStatus.LOADING: frozenset(
        {SourceStatus.READY, SourceStatus.CACHE_AVAILABLE, SourceStatus.ERROR}
    ),
    SourceStatus.READY: frozenset({SourceStatus.LOADING}),
    SourceStatus.CACHE_AVAILABLE: frozenset({SourceStatus.LOADING, SourceStatus.READY}),
    SourceStatus.ERROR: frozenset({SourceStatus.LOADING, SourceStatus.CACHE_AVAILABLE}),
}


def can_transition(current: SourceStatus, target: SourceStatus) -> bool:
    """Return whether transitioning from `current` to `target` is valid."""
    return target in _ALLOWED_TRANSITIONS.get(current, frozenset())


@dataclass(frozen=True, slots=True)
class CurrencyOptionDTO:
    """Presentation-friendly currency option for selection lists."""

    code: str
    name_ru: str
    nominal: int
    is_mdl: bool
    flag_key: str | None


@dataclass(frozen=True, slots=True)
class ConversionOutcomeDTO:
    """Result of validating and executing a currency conversion."""

    is_valid: bool
    display_amount: Decimal | None = None
    formatted_display: str | None = None
    exact_amount: Decimal | None = None
    pair_rate_text: str | None = None
    publication_date: date | None = None
    source_name: str = BNM_SOURCE_NAME
    is_current: bool = False
    error_message: str | None = None


@dataclass(frozen=True, slots=True)
class RatesRefreshOutcomeDTO:
    """Result of loading cached rates or refreshing from BNM."""

    status: SourceStatus
    freshness: FreshnessKind
    snapshot: RateSnapshot | None
    pending_cache_snapshot: RateSnapshot | None = None
    is_online: bool = False
    publication_date: date | None = None
    fetched_at: datetime | None = None
    status_message: str = ""
    error_message: str | None = None
    cache_warning: str | None = None
