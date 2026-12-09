from datetime import date, datetime
from decimal import Decimal

import pytest
from src.domain.models import (
    BNM_SOURCE_NAME,
    CacheEnvelope,
    ConversionRequest,
    ConversionResult,
    Currency,
    CurrencyRate,
    RateSnapshot,
)

TODAY = date(2026, 12, 9)
NOW = datetime(2026, 12, 9, 12)


def rate(code: str, value: str = "1") -> CurrencyRate:
    return CurrencyRate(code, 1, Decimal(value), TODAY)


def valid_rates() -> dict[str, CurrencyRate]:
    return {"MDL": rate("MDL"), "EUR": rate("EUR", "19.5")}


@pytest.mark.parametrize(
    ("kwargs", "expected_code", "expected_name", "expected_flag"),
    [
        (
            {
                "code": "EUR",
                "name_ru": " Евро ",
                "nominal": 1,
                "is_mdl": False,
                "flag_key": " us ",
            },
            "EUR",
            "Евро",
            "us",
        ),
        (
            {
                "code": "MDL",
                "name_ru": "Лей",
                "nominal": 1,
                "is_mdl": True,
                "flag_key": "md",
            },
            "MDL",
            "Лей",
            "md",
        ),
    ],
)
def test_currency_normalizes_text_and_accepts_valid_metadata(
    kwargs: dict,
    expected_code: str,
    expected_name: str,
    expected_flag: str | None,
) -> None:
    currency = Currency(**kwargs)

    assert currency.code == expected_code
    assert currency.name_ru == expected_name
    assert currency.flag_key == expected_flag


@pytest.mark.parametrize(
    ("field", "value", "error"),
    [
        ("code", "", ValueError),
        ("code", "eur", ValueError),
        ("code", "EU", ValueError),
        ("code", "E2R", ValueError),
        ("name_ru", " ", ValueError),
        ("nominal", 0, ValueError),
        ("nominal", True, ValueError),
        ("nominal", 1.0, ValueError),
        ("is_mdl", "false", TypeError),
        ("is_mdl", True, ValueError),
        ("flag_key", " ", ValueError),
    ],
)
def test_currency_rejects_invalid_invariants(
    field: str,
    value: object,
    error: type[Exception],
) -> None:
    values = {"code": "EUR", "name_ru": "Евро", "nominal": 1, "is_mdl": False}
    values[field] = value
    with pytest.raises(error):
        Currency(**values)


@pytest.mark.parametrize(
    ("value", "error"),
    [
        (1.0, TypeError),
        (Decimal("NaN"), ValueError),
        (Decimal("Infinity"), ValueError),
        (Decimal("0"), ValueError),
        (Decimal("-1"), ValueError),
    ],
)
def test_currency_rate_rejects_non_decimal_or_non_positive_rate(
    value: object,
    error: type[Exception],
) -> None:
    with pytest.raises(error):
        CurrencyRate("EUR", 1, value, TODAY)


def test_currency_rate_validates_mdl_value_and_date_type() -> None:
    with pytest.raises(ValueError, match="MDL"):
        CurrencyRate("MDL", 1, Decimal("2"), TODAY)
    with pytest.raises(TypeError, match="date"):
        CurrencyRate("EUR", 1, Decimal("1"), NOW)


@pytest.mark.parametrize(
    ("rates", "error"),
    [
        ({}, ValueError),
        ({"EUR": rate("EUR")}, ValueError),
        ({"MDL": object(), "EUR": rate("EUR")}, TypeError),
        ({"USD": rate("EUR"), "MDL": rate("MDL")}, ValueError),
    ],
)
def test_snapshot_requires_matching_mdl_and_foreign_rates(
    rates: dict,
    error: type[Exception],
) -> None:
    with pytest.raises(error):
        RateSnapshot(BNM_SOURCE_NAME, NOW, TODAY, True, rates)


def test_snapshot_freezes_rates_and_catalog_mappings() -> None:
    rates = valid_rates()
    catalog = {"EUR": Currency("EUR", "Евро", 1, False)}
    snapshot = RateSnapshot(BNM_SOURCE_NAME, NOW, TODAY, True, rates, catalog)

    rates["USD"] = rate("USD")
    catalog["USD"] = Currency("USD", "Доллар", 1, False)

    assert "USD" not in snapshot.currencies
    assert "USD" not in snapshot.catalog
    with pytest.raises(TypeError):
        snapshot.currencies["USD"] = rate("USD")
    with pytest.raises(TypeError):
        snapshot.catalog["USD"] = Currency("USD", "Доллар", 1, False)


@pytest.mark.parametrize(
    ("amount", "error"),
    [
        (0.01, TypeError),
        (Decimal("0"), ValueError),
        (Decimal("-0.01"), ValueError),
        (Decimal("NaN"), ValueError),
        (Decimal("0.001"), ValueError),
        (Decimal("1000000000"), ValueError),
    ],
)
def test_conversion_request_rejects_invalid_amounts(amount: object, error: type[Exception]) -> None:
    with pytest.raises(error):
        ConversionRequest(amount, "EUR", "MDL")


def test_conversion_request_normalizes_currency_codes_and_enforces_range() -> None:
    request = ConversionRequest(Decimal("0.01"), " eur ", " mdl ")

    assert request.amount == Decimal("0.01")
    assert (request.source_code, request.target_code) == ("EUR", "MDL")
    assert ConversionRequest(Decimal("999999999.99"), "EUR", "MDL").amount == Decimal(
        "999999999.99"
    )


@pytest.mark.parametrize("field", ["source_code", "target_code"])
def test_conversion_request_rejects_missing_currency_codes(field: str) -> None:
    values = {
        "amount": Decimal("1.00"),
        "source_code": "EUR",
        "target_code": "MDL",
    }
    values[field] = " "
    with pytest.raises(ValueError):
        ConversionRequest(**values)


@pytest.mark.parametrize("field_value", [1.0, Decimal("NaN")])
def test_conversion_result_rejects_non_finite_exact_or_display_amount(field_value: object) -> None:
    with pytest.raises((TypeError, ValueError)):
        ConversionResult(field_value, Decimal("1.00"), Decimal("1"), Decimal("1"), TODAY, True)


def test_cache_envelope_validates_schema_source_and_maps_rates() -> None:
    with pytest.raises(ValueError, match="schema_version"):
        CacheEnvelope(2, BNM_SOURCE_NAME, TODAY, NOW, valid_rates())
    with pytest.raises(ValueError, match="schema_version"):
        CacheEnvelope(True, BNM_SOURCE_NAME, TODAY, NOW, valid_rates())
    with pytest.raises(ValueError, match="source"):
        CacheEnvelope(1, " ", TODAY, NOW, valid_rates())
    with pytest.raises(TypeError, match="datetime"):
        CacheEnvelope(1, BNM_SOURCE_NAME, TODAY, TODAY, valid_rates())
    envelope = CacheEnvelope(1, BNM_SOURCE_NAME, TODAY, NOW, valid_rates())
    assert envelope.rates["EUR"].normalized_rate == Decimal("19.5")
