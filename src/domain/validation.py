"""Strict monetary input and rate string parsing using Decimal only."""

from __future__ import annotations

import re
from decimal import Decimal, InvalidOperation

from src.domain.exceptions import AmountValidationError, InvalidRateDataError
from src.domain.models import MAX_AMOUNT, MIN_AMOUNT

_AMOUNT_PATTERN = re.compile(r"^\d+(?:[.,]\d+)?$")
_RATE_DECIMAL_PATTERN = re.compile(r"^\d+(?:[.,]\d+)?$")


def parse_amount_input(raw: str) -> Decimal:
    """Parse and validate a user-entered monetary amount string into Decimal.

    Accepts values from 0.01 to 999999999.99 inclusive with `.` or `,` as the
    decimal separator and at most 2 fractional digits.
    """
    if not isinstance(raw, str):
        raise AmountValidationError("Сумма должна быть передана строкой.")

    trimmed = raw.strip()
    if not trimmed:
        raise AmountValidationError("Введите сумму для конвертации.")

    if trimmed.startswith("-"):
        raise AmountValidationError("Сумма должна быть больше нуля (от 0,01).")

    if not _AMOUNT_PATTERN.fullmatch(trimmed):
        raise AmountValidationError(
            "Некорректный формат суммы. Используйте положительное число с точкой или запятой."
        )

    canonical = trimmed.replace(",", ".")
    if "." in canonical:
        _, fractional = canonical.split(".", maxsplit=1)
        if len(fractional) > 2:
            raise AmountValidationError(
                "Укажите не более двух знаков после десятичного разделителя."
            )

    try:
        amount = Decimal(canonical)
    except InvalidOperation as exc:
        raise AmountValidationError("Не удалось распознать числовое значение суммы.") from exc

    if not amount.is_finite() or amount <= Decimal("0"):
        raise AmountValidationError("Сумма должна быть больше нуля (от 0,01).")
    if amount < MIN_AMOUNT:
        raise AmountValidationError("Минимальная допустимая сумма — 0,01.")
    if amount > MAX_AMOUNT:
        raise AmountValidationError("Максимальная допустимая сумма — 999 999 999,99.")

    return amount


def parse_positive_decimal_str(raw: str, field_name: str = "Value") -> Decimal:
    """Parse a positive finite Decimal strictly from string (never via float)."""
    if not isinstance(raw, str):
        raise InvalidRateDataError(f"{field_name} must be a string")

    trimmed = raw.strip()
    if not trimmed or not _RATE_DECIMAL_PATTERN.fullmatch(trimmed):
        raise InvalidRateDataError(f"Invalid numeric {field_name}: {raw!r}")

    canonical = trimmed.replace(",", ".")
    try:
        value = Decimal(canonical)
    except InvalidOperation as exc:
        raise InvalidRateDataError(f"Unparseable Decimal {field_name}: {raw!r}") from exc

    if not value.is_finite() or value <= Decimal("0"):
        raise InvalidRateDataError(f"{field_name} must be positive and finite, got {raw!r}")
    return value


def parse_positive_int_str(raw: str, field_name: str = "Nominal") -> int:
    """Parse a strictly positive integer from a string."""
    if not isinstance(raw, str):
        raise InvalidRateDataError(f"{field_name} must be a string")

    trimmed = raw.strip()
    if not trimmed.isdigit():
        raise InvalidRateDataError(f"Invalid integer {field_name}: {raw!r}")

    value = int(trimmed)
    if value <= 0:
        raise InvalidRateDataError(f"{field_name} must be greater than zero, got {raw!r}")
    return value
