"""XML parser and validator for official BNM exchange rate responses."""

from __future__ import annotations

import xml.etree.ElementTree as ET
from datetime import date, datetime
from decimal import Decimal

from src.domain.conversion import mdl_rate, normalize_rate
from src.domain.currency_catalog import resolve_currency_name_ru, resolve_flag_key
from src.domain.exceptions import (
    InvalidRateDataError,
    InvalidSourceResponseError,
    NoPublishedRatesError,
)
from src.domain.models import (
    BNM_SOURCE_NAME,
    MDL_CODE,
    Currency,
    CurrencyRate,
    RateSnapshot,
)
from src.domain.validation import parse_positive_decimal_str, parse_positive_int_str


class BnmXmlParser:
    """Parses and validates BNM `<ValCurs>` XML payloads into normalized RateSnapshots."""

    def parse_rates(
        self,
        raw_xml: bytes,
        requested_date: date,
        fetched_at: datetime,
    ) -> RateSnapshot:
        """Parse raw BNM XML bytes into a validated `RateSnapshot`."""
        if not raw_xml or not raw_xml.strip():
            raise InvalidSourceResponseError("BNM XML payload is empty.")

        try:
            root = ET.fromstring(raw_xml)
        except ET.ParseError as exc:
            raise InvalidSourceResponseError(f"Malformed BNM XML: {exc}") from exc

        if root.tag != "ValCurs":
            raise InvalidSourceResponseError(f"Unexpected XML root tag: {root.tag!r}")

        raw_date = (root.attrib.get("Date") or "").strip()
        if not raw_date:
            raise InvalidSourceResponseError("BNM XML missing ValCurs Date attribute.")

        try:
            publication_date = datetime.strptime(raw_date, "%d.%m.%Y").date()
        except ValueError as exc:
            raise InvalidSourceResponseError(
                f"Invalid ValCurs Date format {raw_date!r}; expected DD.MM.YYYY."
            ) from exc

        valutes = root.findall("Valute")
        if not valutes:
            raise NoPublishedRatesError(
                f"BNM XML for {raw_date} contains no <Valute> currency entries."
            )

        rates: dict[str, CurrencyRate] = {}
        catalog: dict[str, Currency] = {}

        for valute in valutes:
            code, nominal, normalized, currency = self._parse_valute(valute, publication_date)
            if code in rates:
                raise InvalidSourceResponseError(f"Duplicate currency code {code!r} in BNM XML.")
            if code == MDL_CODE:
                raise InvalidSourceResponseError("Unexpected MDL entry in foreign XML list.")
            rates[code] = CurrencyRate(
                currency_code=code,
                nominal=nominal,
                normalized_rate=normalized,
                publication_date=publication_date,
            )
            catalog[code] = currency

        # Synthesize official base currency MDL = 1
        rates[MDL_CODE] = CurrencyRate(
            currency_code=MDL_CODE,
            nominal=1,
            normalized_rate=mdl_rate(),
            publication_date=publication_date,
        )
        catalog[MDL_CODE] = Currency(
            code=MDL_CODE,
            name_ru=resolve_currency_name_ru(MDL_CODE),
            nominal=1,
            is_mdl=True,
            flag_key=resolve_flag_key(MDL_CODE),
        )

        return RateSnapshot(
            source=BNM_SOURCE_NAME,
            fetched_at=fetched_at,
            publication_date=publication_date,
            is_current=(publication_date == requested_date),
            currencies=rates,
            catalog=catalog,
        )

    def _parse_valute(
        self,
        element: ET.Element,
        publication_date: date,
    ) -> tuple[str, int, Decimal, Currency]:
        raw_code = element.findtext("CharCode")
        raw_nominal = element.findtext("Nominal")
        raw_value = element.findtext("Value")
        raw_name = element.findtext("Name")

        if raw_code is None or not raw_code.strip():
            raise InvalidSourceResponseError("Currency entry missing <CharCode>.")
        code = raw_code.strip().upper()
        if not code.isalpha() or len(code) < 3:
            raise InvalidSourceResponseError(f"Invalid <CharCode> value: {raw_code!r}")
        if code == MDL_CODE:
            raise InvalidSourceResponseError("Unexpected MDL entry in foreign XML list.")

        if raw_nominal is None or raw_value is None:
            raise InvalidSourceResponseError(f"Currency {code} missing <Nominal> or <Value>.")

        try:
            nominal = parse_positive_int_str(raw_nominal, field_name=f"{code}.Nominal")
            value = parse_positive_decimal_str(raw_value, field_name=f"{code}.Value")
            normalized = normalize_rate(value, nominal)
        except InvalidRateDataError as exc:
            raise InvalidSourceResponseError(str(exc)) from exc

        currency = Currency(
            code=code,
            name_ru=resolve_currency_name_ru(code, fallback_name=raw_name),
            nominal=nominal,
            is_mdl=False,
            flag_key=resolve_flag_key(code),
        )
        return code, nominal, normalized, currency
