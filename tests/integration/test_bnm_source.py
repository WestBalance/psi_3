from datetime import date, datetime
from unittest.mock import Mock

import pytest
import requests
from src.domain.exceptions import InvalidSourceResponseError, NetworkUnavailableError
from src.infrastructure.bnm_http_client import BnmHttpClient
from src.infrastructure.bnm_xml_parser import BnmXmlParser


def test_http_client_and_parser_integrate_without_external_network(bnm_xml: bytes) -> None:
    response = Mock(status_code=200, content=bnm_xml)
    session = Mock()
    session.get.return_value = response
    client = BnmHttpClient(session=session)

    payload = client.fetch_rates_xml(date(2026, 12, 9))
    snapshot = BnmXmlParser().parse_rates(
        payload,
        date(2026, 12, 9),
        datetime(2026, 12, 9, 12),
    )

    assert snapshot.currencies["JPY"].normalized_rate.as_tuple().exponent == -4
    assert snapshot.currencies["MDL"].normalized_rate == 1
    session.get.assert_called_once()


@pytest.mark.parametrize(
    ("http_error", "expected"),
    [
        (requests.Timeout("timeout"), NetworkUnavailableError),
        (requests.ConnectionError("offline"), NetworkUnavailableError),
    ],
)
def test_http_error_is_classified_before_parser_is_called(
    http_error: Exception,
    expected: type[Exception],
) -> None:
    session = Mock()
    session.get.side_effect = http_error

    with pytest.raises(expected):
        BnmHttpClient(session=session).fetch_rates_xml(date(2026, 12, 9))


def test_invalid_xml_is_reported_as_source_error(bnm_xml: bytes) -> None:
    session = Mock()
    session.get.return_value = Mock(status_code=200, content=b"<broken")
    payload = BnmHttpClient(session=session).fetch_rates_xml(date(2026, 12, 9))

    with pytest.raises(InvalidSourceResponseError):
        BnmXmlParser().parse_rates(
            payload,
            date(2026, 12, 9),
            datetime(2026, 12, 9),
        )
