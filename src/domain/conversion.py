"""Decimal-only currency rate normalization and conversion calculations."""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal, localcontext

from src.domain.exceptions import CurrencyNotFoundError, InvalidRateDataError
from src.domain.models import (
    INTERNAL_DECIMAL_PRECISION,
    ConversionRequest,
    ConversionResult,
    RateSnapshot,
)

_DISPLAY_QUANT = Decimal("0.01")


def mdl_rate() -> Decimal:
    """Return the canonical normalized rate for Moldovan Leu (MDL)."""
    return Decimal("1")


def normalize_rate(value: Decimal, nominal: int) -> Decimal:
    """Normalize a BNM currency rate as Value / Nominal with 50-digit Decimal precision."""
    if isinstance(value, float) or not isinstance(value, Decimal):
        raise InvalidRateDataError("Rate value must be a Decimal")
    if not value.is_finite() or value <= Decimal("0"):
        raise InvalidRateDataError("Rate value must be positive and finite")
    if isinstance(nominal, bool) or not isinstance(nominal, int) or nominal <= 0:
        raise InvalidRateDataError("Currency nominal must be a positive integer")

    with localcontext() as ctx:
        ctx.prec = INTERNAL_DECIMAL_PRECISION
        return value / Decimal(nominal)


def round_for_display(amount: Decimal) -> Decimal:
    """Round an exact Decimal amount to two decimal places using ROUND_HALF_UP."""
    if isinstance(amount, float) or not isinstance(amount, Decimal) or not amount.is_finite():
        raise InvalidRateDataError("Amount for display rounding must be a finite Decimal")

    with localcontext() as ctx:
        ctx.prec = INTERNAL_DECIMAL_PRECISION
        return amount.quantize(_DISPLAY_QUANT, rounding=ROUND_HALF_UP)


def calculate_pair_rate(source_rate: Decimal, target_rate: Decimal) -> Decimal:
    """Calculate unrounded cross/direct rate (1 source unit in target units)."""
    if (
        isinstance(source_rate, float)
        or isinstance(target_rate, float)
        or not isinstance(source_rate, Decimal)
        or not isinstance(target_rate, Decimal)
    ):
        raise InvalidRateDataError("Rates must be Decimal instances")
    if (
        not source_rate.is_finite()
        or not target_rate.is_finite()
        or source_rate <= Decimal("0")
        or target_rate <= Decimal("0")
    ):
        raise InvalidRateDataError("Rates must be positive finite Decimals")

    with localcontext() as ctx:
        ctx.prec = INTERNAL_DECIMAL_PRECISION
        return source_rate / target_rate


def convert_amount(request: ConversionRequest, snapshot: RateSnapshot) -> ConversionResult:
    """Convert monetary amount using normalized rates from snapshot.

    - Direct (foreign -> MDL), reverse (MDL -> foreign), and cross (foreign -> foreign)
      use `amount * source_rate / target_rate` with 50 significant digits and no
      intermediate rounding.
    - Same-currency conversions preserve the exact source amount without multiplication.
    - `ROUND_HALF_UP` to 2 decimal places is applied only to `display_amount`.
    """
    source_entry = snapshot.currencies.get(request.source_code)
    if source_entry is None:
        raise CurrencyNotFoundError(f"Валюта {request.source_code} отсутствует в текущих курсах.")

    target_entry = snapshot.currencies.get(request.target_code)
    if target_entry is None:
        raise CurrencyNotFoundError(f"Валюта {request.target_code} отсутствует в текущих курсах.")

    source_rate = source_entry.normalized_rate
    target_rate = target_entry.normalized_rate

    if source_rate <= Decimal("0") or target_rate <= Decimal("0"):
        raise InvalidRateDataError("Обнаружен некорректный неположительный курс валюты.")

    if request.source_code == request.target_code:
        exact_amount = request.amount
    else:
        with localcontext() as ctx:
            ctx.prec = INTERNAL_DECIMAL_PRECISION
            exact_amount = (request.amount * source_rate) / target_rate

    display_amount = round_for_display(exact_amount)
    return ConversionResult(
        exact_amount=exact_amount,
        display_amount=display_amount,
        source_rate=source_rate,
        target_rate=target_rate,
        publication_date=snapshot.publication_date,
        is_current=snapshot.is_current,
    )
