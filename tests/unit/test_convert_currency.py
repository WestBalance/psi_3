from datetime import date
from decimal import Decimal

import pytest
from src.application.convert_currency import (
    ConvertCurrencyUseCase,
    extract_currency_options,
    format_decimal_grouped,
    format_pair_rate,
)
from src.domain.models import RateSnapshot


def test_application_conversion_returns_exact_and_formatted_result(snapshot: RateSnapshot) -> None:
    outcome = ConvertCurrencyUseCase().execute("100", "EUR", "MDL", snapshot)

    assert outcome.is_valid is True
    assert outcome.display_amount == Decimal("1950.00")
    assert outcome.formatted_display == "1 950,00"
    assert outcome.exact_amount == Decimal("1950")
    assert outcome.pair_rate_text == "1 EUR = 19,5000 MDL"
    assert outcome.publication_date == date(2026, 12, 9)
    assert outcome.source_name == snapshot.source
    assert outcome.is_current is True


@pytest.mark.parametrize(
    ("amount", "source", "target", "error"),
    [
        ("bad", "EUR", "MDL", "формат"),
        ("1", "EUR", "MDL", "ещё не загружены"),
        ("1", "", "MDL", "Выберите"),
        ("1", "EUR", "", "Выберите"),
        ("1", "XXX", "MDL", "отсутствует"),
    ],
)
def test_application_conversion_returns_actionable_input_errors(
    snapshot: RateSnapshot,
    amount: str,
    source: str,
    target: str,
    error: str,
) -> None:
    available_snapshot = None if error == "ещё не загружены" else snapshot

    outcome = ConvertCurrencyUseCase().execute(amount, source, target, available_snapshot)

    assert outcome.is_valid is False
    assert error in (outcome.error_message or "")


@pytest.mark.parametrize(
    ("raw", "expected_error"),
    [("1", None), ("0", "Сумма"), ("1.234", "знаков")],
)
def test_amount_only_validation(raw: str, expected_error: str | None) -> None:
    result = ConvertCurrencyUseCase().validate_amount_only(raw)
    if expected_error is None:
        assert result is None
    else:
        assert expected_error in (result or "")


def test_format_helpers_handle_same_and_small_pair_rates() -> None:
    assert format_decimal_grouped(Decimal("1234567.89")) == "1 234 567,89"
    assert format_pair_rate("EUR", "EUR", Decimal("19.5"), Decimal("19.5")) == (
        "1 EUR = 1,0000 EUR"
    )
    assert format_pair_rate("AAA", "BBB", Decimal("0.001"), Decimal("10")) == (
        "1 AAA = 0,000100 BBB"
    )
    assert format_pair_rate("EUR", "USD", Decimal("19.5"), Decimal("17.8")) == (
        "1 EUR = 1,0955 USD"
    )


def test_currency_options_sort_and_fallback_for_missing_catalog(snapshot: RateSnapshot) -> None:
    assert extract_currency_options(None) == []
    options = extract_currency_options(snapshot)
    assert [option.code for option in options] == ["MDL", "EUR", "USD", "RON", "JPY"]

    no_catalog = RateSnapshot(
        source=snapshot.source,
        fetched_at=snapshot.fetched_at,
        publication_date=snapshot.publication_date,
        is_current=snapshot.is_current,
        currencies=snapshot.currencies,
    )
    fallback_options = extract_currency_options(no_catalog)
    assert fallback_options[0].code == "MDL"
    assert next(option for option in fallback_options if option.code == "EUR").name_ru == "Евро"
    assert next(option for option in fallback_options if option.code == "JPY").flag_key == "jp"
