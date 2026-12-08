"""Immutable domain entities and invariant checks for CurrencyFlow."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal
from types import MappingProxyType

BNM_SOURCE_NAME = "Национальный банк Молдовы"
MDL_CODE = "MDL"
INTERNAL_DECIMAL_PRECISION = 50
SUPPORTED_CACHE_SCHEMA_VERSION = 1

MIN_AMOUNT = Decimal("0.01")
MAX_AMOUNT = Decimal("999999999.99")


def _require_non_empty_str(value: object, field_name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field_name} must be a non-empty string")
    return value


def _require_positive_int(value: object, field_name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise ValueError(f"{field_name} must be a positive integer")
    return value


def _require_finite_positive_decimal(value: object, field_name: str) -> Decimal:
    if isinstance(value, float) or not isinstance(value, Decimal):
        raise TypeError(f"{field_name} must be a Decimal, not {type(value).__name__}")
    if not value.is_finite() or value <= Decimal("0"):
        raise ValueError(f"{field_name} must be a positive finite Decimal")
    return value


def _require_finite_decimal(value: object, field_name: str) -> Decimal:
    if isinstance(value, float) or not isinstance(value, Decimal):
        raise TypeError(f"{field_name} must be a Decimal, not {type(value).__name__}")
    if not value.is_finite():
        raise ValueError(f"{field_name} must be a finite Decimal")
    return value


def _require_date(value: object, field_name: str) -> date:
    if isinstance(value, datetime) or not isinstance(value, date):
        raise TypeError(f"{field_name} must be a datetime.date")
    return value


def _require_datetime(value: object, field_name: str) -> datetime:
    if not isinstance(value, datetime):
        raise TypeError(f"{field_name} must be a datetime.datetime")
    return value


@dataclass(frozen=True, slots=True)
class Currency:
    """Represents a selectable currency published by BNM (including MDL)."""

    code: str
    name_ru: str
    nominal: int
    is_mdl: bool
    flag_key: str | None = None

    def __post_init__(self) -> None:
        code = _require_non_empty_str(self.code, "Currency.code").strip()
        if code != code.upper() or not code.isalpha() or len(code) < 3:
            raise ValueError(f"Currency.code must be uppercase alphabetic ISO code, got {code!r}")
        name_ru = _require_non_empty_str(self.name_ru, "Currency.name_ru").strip()
        nominal = _require_positive_int(self.nominal, "Currency.nominal")
        if not isinstance(self.is_mdl, bool):
            raise TypeError("Currency.is_mdl must be a bool")
        if (code == MDL_CODE) != self.is_mdl:
            raise ValueError("Currency.is_mdl must be True if and only if code == 'MDL'")
        if self.flag_key is not None:
            flag_key = _require_non_empty_str(self.flag_key, "Currency.flag_key").strip()
            object.__setattr__(self, "flag_key", flag_key)
        object.__setattr__(self, "code", code)
        object.__setattr__(self, "name_ru", name_ru)
        object.__setattr__(self, "nominal", nominal)


@dataclass(frozen=True, slots=True)
class CurrencyRate:
    """Represents a normalized official exchange rate relative to MDL."""

    currency_code: str
    nominal: int
    normalized_rate: Decimal
    publication_date: date

    def __post_init__(self) -> None:
        code = _require_non_empty_str(self.currency_code, "CurrencyRate.currency_code").strip()
        if code != code.upper() or not code.isalpha() or len(code) < 3:
            raise ValueError(f"Invalid currency_code: {code!r}")
        nominal = _require_positive_int(self.nominal, "CurrencyRate.nominal")
        normalized_rate = _require_finite_positive_decimal(
            self.normalized_rate,
            "CurrencyRate.normalized_rate",
        )
        publication_date = _require_date(self.publication_date, "CurrencyRate.publication_date")
        if code == MDL_CODE and normalized_rate != Decimal("1"):
            raise ValueError("MDL normalized_rate must equal Decimal('1')")
        object.__setattr__(self, "currency_code", code)
        object.__setattr__(self, "nominal", nominal)
        object.__setattr__(self, "normalized_rate", normalized_rate)
        object.__setattr__(self, "publication_date", publication_date)


def _freeze_rates_map(rates: Mapping[str, CurrencyRate]) -> Mapping[str, CurrencyRate]:
    if not isinstance(rates, Mapping) or not rates:
        raise ValueError("rates must be a non-empty mapping")
    frozen: dict[str, CurrencyRate] = {}
    for key, rate in rates.items():
        if not isinstance(rate, CurrencyRate):
            raise TypeError("All rate entries must be CurrencyRate instances")
        if key != rate.currency_code:
            raise ValueError(f"Rate key {key!r} does not match {rate.currency_code!r}")
        frozen[key] = rate
    if MDL_CODE not in frozen:
        raise ValueError("Rates snapshot must include MDL")
    if len(frozen) < 2:
        raise ValueError("Rates snapshot must include at least one foreign currency besides MDL")
    return MappingProxyType(frozen)


@dataclass(frozen=True, slots=True)
class RateSnapshot:
    """Represents one complete validated BNM exchange rates snapshot."""

    source: str
    fetched_at: datetime
    publication_date: date
    is_current: bool
    currencies: Mapping[str, CurrencyRate]
    catalog: Mapping[str, Currency] = field(default_factory=lambda: MappingProxyType({}))

    def __post_init__(self) -> None:
        source = _require_non_empty_str(self.source, "RateSnapshot.source").strip()
        fetched_at = _require_datetime(self.fetched_at, "RateSnapshot.fetched_at")
        publication_date = _require_date(self.publication_date, "RateSnapshot.publication_date")
        if not isinstance(self.is_current, bool):
            raise TypeError("RateSnapshot.is_current must be a bool")
        frozen_currencies = _freeze_rates_map(self.currencies)
        frozen_catalog = MappingProxyType(dict(self.catalog))
        object.__setattr__(self, "source", source)
        object.__setattr__(self, "fetched_at", fetched_at)
        object.__setattr__(self, "publication_date", publication_date)
        object.__setattr__(self, "currencies", frozen_currencies)
        object.__setattr__(self, "catalog", frozen_catalog)


@dataclass(frozen=True, slots=True)
class ConversionRequest:
    """Validated conversion request parameters."""

    amount: Decimal
    source_code: str
    target_code: str

    def __post_init__(self) -> None:
        amount = _require_finite_positive_decimal(self.amount, "ConversionRequest.amount")
        if amount < MIN_AMOUNT or amount > MAX_AMOUNT:
            raise ValueError(
                f"ConversionRequest.amount must be within [{MIN_AMOUNT}, {MAX_AMOUNT}]"
            )
        exponent = amount.as_tuple().exponent
        if isinstance(exponent, int) and exponent < -2:
            raise ValueError("ConversionRequest.amount cannot exceed 2 fractional digits")
        source_code = _require_non_empty_str(self.source_code, "ConversionRequest.source_code")
        target_code = _require_non_empty_str(self.target_code, "ConversionRequest.target_code")
        object.__setattr__(self, "amount", amount)
        object.__setattr__(self, "source_code", source_code.strip().upper())
        object.__setattr__(self, "target_code", target_code.strip().upper())


@dataclass(frozen=True, slots=True)
class ConversionResult:
    """Exact and display-rounded conversion outcome."""

    exact_amount: Decimal
    display_amount: Decimal
    source_rate: Decimal
    target_rate: Decimal
    publication_date: date
    is_current: bool

    def __post_init__(self) -> None:
        exact_amount = _require_finite_decimal(self.exact_amount, "ConversionResult.exact_amount")
        display_amount = _require_finite_decimal(
            self.display_amount,
            "ConversionResult.display_amount",
        )
        source_rate = _require_finite_positive_decimal(
            self.source_rate,
            "ConversionResult.source_rate",
        )
        target_rate = _require_finite_positive_decimal(
            self.target_rate,
            "ConversionResult.target_rate",
        )
        publication_date = _require_date(
            self.publication_date,
            "ConversionResult.publication_date",
        )
        if not isinstance(self.is_current, bool):
            raise TypeError("ConversionResult.is_current must be a bool")
        object.__setattr__(self, "exact_amount", exact_amount)
        object.__setattr__(self, "display_amount", display_amount)
        object.__setattr__(self, "source_rate", source_rate)
        object.__setattr__(self, "target_rate", target_rate)
        object.__setattr__(self, "publication_date", publication_date)


@dataclass(frozen=True, slots=True)
class CacheEnvelope:
    """Validated persisted local cache container."""

    schema_version: int
    source: str
    publication_date: date
    fetched_at: datetime
    rates: Mapping[str, CurrencyRate]

    def __post_init__(self) -> None:
        if (
            isinstance(self.schema_version, bool)
            or not isinstance(self.schema_version, int)
            or self.schema_version != SUPPORTED_CACHE_SCHEMA_VERSION
        ):
            raise ValueError(f"Unsupported cache schema_version: {self.schema_version!r}")
        source = _require_non_empty_str(self.source, "CacheEnvelope.source").strip()
        publication_date = _require_date(self.publication_date, "CacheEnvelope.publication_date")
        fetched_at = _require_datetime(self.fetched_at, "CacheEnvelope.fetched_at")
        frozen_rates = _freeze_rates_map(self.rates)
        object.__setattr__(self, "source", source)
        object.__setattr__(self, "publication_date", publication_date)
        object.__setattr__(self, "fetched_at", fetched_at)
        object.__setattr__(self, "rates", frozen_rates)
