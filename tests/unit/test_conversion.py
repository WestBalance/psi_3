from decimal import Decimal, localcontext

import pytest
from src.domain.conversion import (
    calculate_pair_rate,
    convert_amount,
    mdl_rate,
    normalize_rate,
    round_for_display,
)
from src.domain.exceptions import CurrencyNotFoundError, InvalidRateDataError
from src.domain.models import ConversionRequest, CurrencyRate, RateSnapshot


def test_mdl_rate_is_exactly_one() -> None:
    assert mdl_rate() == Decimal("1")


@pytest.mark.parametrize(
    ("value", "nominal", "expected"),
    [
        ("19.5", 1, Decimal("19.5")),
        ("39.5", 10, Decimal("3.95")),
        ("1190", 100, Decimal("11.9")),
    ],
)
def test_normalize_rate_accounts_for_nominal(value: str, nominal: int, expected: Decimal) -> None:
    assert normalize_rate(Decimal(value), nominal) == expected


@pytest.mark.parametrize(
    ("value", "nominal"),
    [
        (19.5, 1),
        (Decimal("0"), 1),
        (Decimal("NaN"), 1),
        (Decimal("1"), 0),
        (Decimal("1"), True),
    ],
)
def test_normalize_rate_rejects_invalid_input(value: object, nominal: int) -> None:
    with pytest.raises(InvalidRateDataError):
        normalize_rate(value, nominal)  # type: ignore[arg-type]


@pytest.mark.parametrize(
    ("amount", "source", "target", "expected"),
    [
        ("100.00", "EUR", "MDL", "1950.0000"),
        ("195.00", "MDL", "EUR", "10.0000"),
        ("100.00", "EUR", "USD", "109.55056179775280898876404494382022471910112359551"),
    ],
)
def test_convert_amount_supports_direct_reverse_and_cross(
    snapshot: RateSnapshot,
    amount: str,
    source: str,
    target: str,
    expected: str,
) -> None:
    result = convert_amount(ConversionRequest(Decimal(amount), source, target), snapshot)

    assert result.exact_amount == Decimal(expected)
    assert result.display_amount == result.exact_amount.quantize(Decimal("0.01"))


def test_same_currency_preserves_exact_input(snapshot: RateSnapshot) -> None:
    result = convert_amount(ConversionRequest(Decimal("10.25"), "EUR", "EUR"), snapshot)

    assert result.exact_amount == Decimal("10.25")
    assert result.display_amount == Decimal("10.25")


def test_conversion_preserves_internal_precision_without_intermediate_rounding(
    snapshot: RateSnapshot,
) -> None:
    with localcontext() as context:
        context.prec = 6
        result = convert_amount(ConversionRequest(Decimal("0.01"), "EUR", "USD"), snapshot)

    assert len(result.exact_amount.as_tuple().digits) >= 40
    assert result.exact_amount == Decimal("0.010955056179775280898876404494382022471910112359551")


@pytest.mark.parametrize(
    ("amount", "expected"),
    [
        ("1.005", "1.01"),
        ("1.004", "1.00"),
        ("1.015", "1.02"),
        ("0.005", "0.01"),
    ],
)
def test_round_for_display_uses_round_half_up(amount: str, expected: str) -> None:
    assert round_for_display(Decimal(amount)) == Decimal(expected)


@pytest.mark.parametrize("amount", [1.0, Decimal("NaN"), Decimal("Infinity")])
def test_round_for_display_rejects_non_finite_or_float(amount: object) -> None:
    with pytest.raises(InvalidRateDataError):
        round_for_display(amount)  # type: ignore[arg-type]


def test_pair_rate_is_unrounded_and_validates_rate_types() -> None:
    assert calculate_pair_rate(Decimal("19.5"), Decimal("17.8")) == Decimal(
        "1.0955056179775280898876404494382022471910112359551"
    )
    with pytest.raises(InvalidRateDataError):
        calculate_pair_rate(Decimal("1"), 2.0)  # type: ignore[arg-type]
    with pytest.raises(InvalidRateDataError):
        calculate_pair_rate(Decimal("0"), Decimal("1"))


@pytest.mark.parametrize(
    ("source", "target"),
    [("XXX", "MDL"), ("EUR", "XXX")],
)
def test_conversion_rejects_missing_currencies(
    snapshot: RateSnapshot,
    source: str,
    target: str,
) -> None:
    with pytest.raises(CurrencyNotFoundError):
        convert_amount(ConversionRequest(Decimal("1"), source, target), snapshot)


def test_conversion_propagates_current_rate_date(snapshot: RateSnapshot) -> None:
    result = convert_amount(ConversionRequest(Decimal("1"), "EUR", "MDL"), snapshot)
    assert result.publication_date == snapshot.publication_date
    assert result.is_current is True


def test_pair_rate_rejects_non_finite_values() -> None:
    with pytest.raises(InvalidRateDataError):
        calculate_pair_rate(Decimal("NaN"), Decimal("1"))


def test_conversion_rejects_invalid_snapshot_rate(snapshot: RateSnapshot) -> None:
    malformed = object.__new__(CurrencyRate)
    object.__setattr__(malformed, "currency_code", "EUR")
    object.__setattr__(malformed, "normalized_rate", Decimal("-1"))
    object.__setattr__(malformed, "nominal", 1)
    object.__setattr__(malformed, "publication_date", snapshot.publication_date)
    invalid_snapshot = RateSnapshot(
        source=snapshot.source,
        fetched_at=snapshot.fetched_at,
        publication_date=snapshot.publication_date,
        is_current=True,
        currencies={"MDL": snapshot.currencies["MDL"], "EUR": malformed},
    )
    with pytest.raises(InvalidRateDataError):
        convert_amount(ConversionRequest(Decimal("1"), "EUR", "MDL"), invalid_snapshot)
