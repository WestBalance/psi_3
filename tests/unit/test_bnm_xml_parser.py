from datetime import date, datetime

import pytest
from src.domain.exceptions import InvalidSourceResponseError, NoPublishedRatesError
from src.infrastructure.bnm_xml_parser import BnmXmlParser

REQUESTED_DATE = date(2026, 12, 9)
FETCHED_AT = datetime(2026, 12, 9, 12)


def xml_with_valute(
    code: str = "EUR",
    nominal: str = "1",
    value: str = "19.5",
    *,
    name: str = "Euro",
    date_text: str = "09.12.2026",
) -> bytes:
    return (
        f'<ValCurs Date="{date_text}"><Valute><CharCode>{code}</CharCode>'
        f"<Nominal>{nominal}</Nominal><Name>{name}</Name><Value>{value}</Value>"
        "</Valute></ValCurs>"
    ).encode()


def test_parser_normalizes_nominal_adds_mdl_and_uses_bnm_name(bnm_xml: bytes) -> None:
    result = BnmXmlParser().parse_rates(bnm_xml, REQUESTED_DATE, FETCHED_AT)

    assert result.source == "Национальный банк Молдовы"
    assert result.publication_date == REQUESTED_DATE
    assert result.is_current is True
    assert result.currencies["JPY"].normalized_rate.as_tuple().exponent == -4
    assert str(result.currencies["JPY"].normalized_rate) == "0.1190"
    assert str(result.currencies["RON"].normalized_rate) == "3.9500"
    assert result.currencies["MDL"].normalized_rate.as_tuple().digits == (1,)
    assert result.catalog["EUR"].name_ru == "Евро"
    assert result.catalog["EUR"].flag_key == "eu"
    assert result.catalog["JPY"].nominal == 100


def test_parser_marks_previous_publication_date_as_not_current() -> None:
    previous_day = date(2026, 12, 8)
    parsed = BnmXmlParser().parse_rates(
        xml_with_valute(date_text="08.12.2026"),
        REQUESTED_DATE,
        FETCHED_AT,
    )
    assert parsed.publication_date == previous_day
    assert parsed.is_current is False


@pytest.mark.parametrize("payload", [b"", b" ", b"\n\t"])
def test_parser_rejects_empty_xml(payload: bytes) -> None:
    with pytest.raises(InvalidSourceResponseError, match="empty"):
        BnmXmlParser().parse_rates(payload, REQUESTED_DATE, FETCHED_AT)


def test_parser_rejects_empty_malformed_and_missing_currency_fixtures(
    empty_xml: bytes,
    malformed_xml: bytes,
    missing_currency_xml: bytes,
) -> None:
    parser = BnmXmlParser()

    with pytest.raises(InvalidSourceResponseError, match="empty"):
        parser.parse_rates(empty_xml, REQUESTED_DATE, FETCHED_AT)
    with pytest.raises(InvalidSourceResponseError, match="Malformed"):
        parser.parse_rates(malformed_xml, REQUESTED_DATE, FETCHED_AT)
    with pytest.raises(InvalidSourceResponseError, match="CharCode"):
        parser.parse_rates(missing_currency_xml, REQUESTED_DATE, FETCHED_AT)


@pytest.mark.parametrize(
    ("payload", "error"),
    [
        (b"<ValCurs><broken></ValCurs>", InvalidSourceResponseError),
        (b"<Rates Date='09.12.2026'/>", InvalidSourceResponseError),
        (b"<ValCurs/>", InvalidSourceResponseError),
        (b"<ValCurs Date='2026-12-09'/>", InvalidSourceResponseError),
        (b"<ValCurs Date='09.12.2026'/>", NoPublishedRatesError),
    ],
)
def test_parser_distinguishes_invalid_xml_and_no_publications(
    payload: bytes,
    error: type[Exception],
) -> None:
    with pytest.raises(error):
        BnmXmlParser().parse_rates(payload, REQUESTED_DATE, FETCHED_AT)


@pytest.mark.parametrize(
    "payload",
    [
        b"<ValCurs Date='09.12.2026'><Valute/></ValCurs>",
        xml_with_valute(code="EU"),
        xml_with_valute(code="E2R"),
        xml_with_valute(nominal=""),
        xml_with_valute(nominal="0"),
        xml_with_valute(nominal="1.5"),
        xml_with_valute(value="0"),
        xml_with_valute(value="Infinity"),
        xml_with_valute(value="1e2"),
        b"<ValCurs Date='09.12.2026'><Valute><CharCode>EUR</CharCode>"
        b"<Nominal>1</Nominal></Valute></ValCurs>",
    ],
)
def test_parser_rejects_incomplete_or_invalid_currency_entries(payload: bytes) -> None:
    with pytest.raises(InvalidSourceResponseError):
        BnmXmlParser().parse_rates(payload, REQUESTED_DATE, FETCHED_AT)


def test_parser_rejects_duplicate_and_unexpected_mdl_codes() -> None:
    entry = (
        b"<Valute><CharCode>EUR</CharCode><Nominal>1</Nominal>"
        b"<Name>Euro</Name><Value>19.5</Value></Valute>"
    )
    duplicate = b"<ValCurs Date='09.12.2026'>" + entry + entry + b"</ValCurs>"
    with pytest.raises(InvalidSourceResponseError, match="Duplicate"):
        BnmXmlParser().parse_rates(duplicate, REQUESTED_DATE, FETCHED_AT)

    with pytest.raises(InvalidSourceResponseError, match="MDL"):
        BnmXmlParser().parse_rates(
            xml_with_valute(code="MDL"),
            REQUESTED_DATE,
            FETCHED_AT,
        )


def test_parser_accepts_decimal_comma_and_unknown_currency_fallback_name() -> None:
    parsed = BnmXmlParser().parse_rates(
        xml_with_valute(code="ABC", nominal="10", value="12,5", name="  Test Money  "),
        REQUESTED_DATE,
        FETCHED_AT,
    )
    assert str(parsed.currencies["ABC"].normalized_rate) == "1.25"
    assert parsed.catalog["ABC"].name_ru == "Test Money"
    assert parsed.catalog["ABC"].flag_key is None


def test_parser_uses_currency_code_when_unknown_name_is_blank() -> None:
    parsed = BnmXmlParser().parse_rates(
        xml_with_valute(code="ABC", name=" "),
        REQUESTED_DATE,
        FETCHED_AT,
    )
    assert parsed.catalog["ABC"].name_ru == "ABC"
