"""Use case for validating input and executing currency conversion."""

from __future__ import annotations

from decimal import Decimal

from src.application.dtos import ConversionOutcomeDTO, CurrencyOptionDTO
from src.domain.conversion import calculate_pair_rate, convert_amount
from src.domain.currency_catalog import resolve_currency_name_ru, resolve_flag_key
from src.domain.exceptions import AmountValidationError, DomainError
from src.domain.models import BNM_SOURCE_NAME, ConversionRequest, RateSnapshot
from src.domain.validation import parse_amount_input


def format_decimal_grouped(value: Decimal, decimals: int = 2) -> str:
    """Format a Decimal with space thousands grouping and comma decimal separator."""
    quantized_str = f"{value:,.{decimals}f}"
    # Python uses ',' for thousands and '.' for decimal; convert to ' ' and ','
    return quantized_str.replace(",", " ").replace(".", ",")


def format_pair_rate(
    source_code: str,
    target_code: str,
    source_rate: Decimal,
    target_rate: Decimal,
) -> str:
    """Format human-readable exchange rate expression for 1 source unit."""
    if source_code == target_code:
        return f"1 {source_code} = 1,0000 {target_code}"

    pair_rate = calculate_pair_rate(source_rate, target_rate)
    # Show 4 decimals by default, or up to 6 for very small cross rates so rate isn't 0,0000
    formatted = f"{pair_rate:.4f}" if pair_rate >= Decimal("0.001") else f"{pair_rate:.6f}"
    return f"1 {source_code} = {formatted.replace('.', ',')} {target_code}"


def extract_currency_options(snapshot: RateSnapshot | None) -> list[CurrencyOptionDTO]:
    """Build sorted list of selectable currencies from a snapshot (MDL first, popular next)."""
    if snapshot is None:
        return []

    priority_order = {"MDL": 0, "EUR": 1, "USD": 2, "RON": 3, "UAH": 4, "RUB": 5, "GBP": 6}
    options: list[CurrencyOptionDTO] = []

    for code, rate in snapshot.currencies.items():
        currency = snapshot.catalog.get(code)
        if currency is not None:
            options.append(
                CurrencyOptionDTO(
                    code=currency.code,
                    name_ru=currency.name_ru,
                    nominal=currency.nominal,
                    is_mdl=currency.is_mdl,
                    flag_key=currency.flag_key,
                )
            )
        else:
            options.append(
                CurrencyOptionDTO(
                    code=code,
                    name_ru=resolve_currency_name_ru(code),
                    nominal=rate.nominal,
                    is_mdl=(code == "MDL"),
                    flag_key=resolve_flag_key(code),
                )
            )

    options.sort(key=lambda item: (priority_order.get(item.code, 100), item.code))
    return options


class ConvertCurrencyUseCase:
    """Application use case coordinating input validation and Domain conversion."""

    def validate_amount_only(self, raw_amount: str) -> str | None:
        """Return validation error message or None if amount string is valid."""
        try:
            parse_amount_input(raw_amount)
        except AmountValidationError as exc:
            return str(exc)
        return None

    def execute(
        self,
        raw_amount: str,
        source_code: str,
        target_code: str,
        snapshot: RateSnapshot | None,
    ) -> ConversionOutcomeDTO:
        """Validate inputs and perform conversion against the supplied RateSnapshot."""
        try:
            amount = parse_amount_input(raw_amount)
        except AmountValidationError as exc:
            return ConversionOutcomeDTO(is_valid=False, error_message=str(exc))

        if snapshot is None:
            return ConversionOutcomeDTO(
                is_valid=False,
                error_message="Курсы валют ещё не загружены. Обновите данные или подтвердите кэш.",
            )

        if not source_code or not target_code:
            return ConversionOutcomeDTO(
                is_valid=False,
                error_message="Выберите исходную и целевую валюты.",
            )

        try:
            request = ConversionRequest(
                amount=amount,
                source_code=source_code,
                target_code=target_code,
            )
            result = convert_amount(request, snapshot)
        except (DomainError, ValueError, TypeError) as exc:
            return ConversionOutcomeDTO(is_valid=False, error_message=str(exc))

        pair_text = format_pair_rate(
            source_code=request.source_code,
            target_code=request.target_code,
            source_rate=result.source_rate,
            target_rate=result.target_rate,
        )
        return ConversionOutcomeDTO(
            is_valid=True,
            display_amount=result.display_amount,
            formatted_display=format_decimal_grouped(result.display_amount, decimals=2),
            exact_amount=result.exact_amount,
            pair_rate_text=pair_text,
            publication_date=result.publication_date,
            source_name=snapshot.source or BNM_SOURCE_NAME,
            is_current=result.is_current,
            error_message=None,
        )
