from decimal import Decimal

import pytest
from src.domain.exceptions import AmountValidationError, InvalidRateDataError
from src.domain.validation import (
    parse_amount_input,
    parse_positive_decimal_str,
    parse_positive_int_str,
)


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("0.01", Decimal("0.01")),
        ("999999999.99", Decimal("999999999.99")),
        ("12.5", Decimal("12.5")),
        (" 12,50 ", Decimal("12.50")),
        ("0001", Decimal("1")),
    ],
)
def test_parse_amount_accepts_supported_amounts(raw: str, expected: Decimal) -> None:
    assert parse_amount_input(raw) == expected


@pytest.mark.parametrize(
    "raw",
    [
        "",
        " ",
        "0",
        "0.00",
        "-1",
        "+1",
        "1,000.00",
        "1.234",
        "1000000000",
        "1e2",
        "Infinity",
        "NaN",
        ".5",
        "1.",
        "1,2.3",
        "1 000",
    ],
)
def test_parse_amount_rejects_empty_zero_negative_and_malformed_values(raw: str) -> None:
    with pytest.raises(AmountValidationError):
        parse_amount_input(raw)


def test_parse_amount_rejects_non_string_input() -> None:
    with pytest.raises(AmountValidationError, match="строкой"):
        parse_amount_input(10)  # type: ignore[arg-type]


@pytest.mark.parametrize(
    ("raw", "expected"),
    [("19.5000", Decimal("19.5000")), (" 11,9 ", Decimal("11.9"))],
)
def test_parse_positive_decimal_uses_string_values(raw: str, expected: Decimal) -> None:
    assert parse_positive_decimal_str(raw) == expected


@pytest.mark.parametrize("raw", ["", " ", "0", "-1", "1e3", "NaN", "Infinity", ".5", "1."])
def test_parse_positive_decimal_rejects_invalid_values(raw: str) -> None:
    with pytest.raises(InvalidRateDataError):
        parse_positive_decimal_str(raw, "Value")


@pytest.mark.parametrize("raw", ["1", "100", " 10 "])
def test_parse_positive_int_accepts_positive_integers(raw: str) -> None:
    assert parse_positive_int_str(raw) == int(raw.strip())


@pytest.mark.parametrize("raw", ["", "0", "-1", "1.0", "1e2", " 1.2 "])
def test_parse_positive_int_rejects_non_integer_values(raw: str) -> None:
    with pytest.raises(InvalidRateDataError):
        parse_positive_int_str(raw)


@pytest.mark.parametrize("raw", [10, None])
def test_rate_parsers_reject_non_string_inputs(raw: object) -> None:
    with pytest.raises(InvalidRateDataError):
        parse_positive_decimal_str(raw)  # type: ignore[arg-type]
    with pytest.raises(InvalidRateDataError):
        parse_positive_int_str(raw)  # type: ignore[arg-type]
