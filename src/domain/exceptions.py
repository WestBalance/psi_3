"""Typed domain exceptions for CurrencyFlow."""

from __future__ import annotations


class DomainError(Exception):
    """Base exception for domain and application rule violations."""


class AmountValidationError(DomainError):
    """Raised when a user-entered monetary amount violates validation rules."""


class CurrencyNotFoundError(DomainError):
    """Raised when a requested currency code is absent from available rates."""


class InvalidRateDataError(DomainError):
    """Raised when rate or nominal values violate financial invariants."""


class NetworkUnavailableError(DomainError):
    """Raised when the official BNM source cannot be reached within budget."""


class NoPublishedRatesError(DomainError):
    """Raised when BNM has not published rates for the requested date."""


class InvalidSourceResponseError(DomainError):
    """Raised when the BNM response is empty, malformed, or fails validation."""


class CacheCorruptedError(DomainError):
    """Raised when the local rate cache exists but is unreadable or invalid."""
