from datetime import date
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
import requests
from src.domain.exceptions import (
    InvalidSourceResponseError,
    NetworkUnavailableError,
    NoPublishedRatesError,
)
from src.infrastructure.bnm_http_client import BnmHttpClient

TARGET_DATE = date(2026, 12, 9)


def response(status: int = 200, content: bytes = b"<ValCurs/>") -> SimpleNamespace:
    return SimpleNamespace(status_code=status, content=content)


def test_http_client_requests_xml_with_bnm_parameters_and_default_timeouts() -> None:
    session = Mock()
    session.get.return_value = response(content=b"<ValCurs/>")
    client = BnmHttpClient(endpoint="https://example.test/rates", session=session)

    result = client.fetch_rates_xml(TARGET_DATE)

    assert result == b"<ValCurs/>"
    session.get.assert_called_once_with(
        "https://example.test/rates",
        params={"get_xml": "1", "date": "09.12.2026"},
        timeout=(3.0, 5.0),
        headers={"Accept": "application/xml, text/xml;q=0.9"},
    )


def test_http_client_bounds_timeout_to_remaining_operation_budget() -> None:
    session = Mock()
    session.get.return_value = response()

    BnmHttpClient(session=session).fetch_rates_xml(TARGET_DATE, timeout_seconds=2.0)

    assert session.get.call_args.kwargs["timeout"] == (1.0, 1.0)


@pytest.mark.parametrize("timeout", [0.0, -1.0])
def test_http_client_rejects_exhausted_budget(timeout: float) -> None:
    with pytest.raises(NetworkUnavailableError, match="No time remains"):
        BnmHttpClient().fetch_rates_xml(TARGET_DATE, timeout_seconds=timeout)


def test_http_client_distinguishes_no_publication_server_and_bad_status() -> None:
    for status, expected in [
        (404, NoPublishedRatesError),
        (503, NetworkUnavailableError),
        (302, InvalidSourceResponseError),
    ]:
        session = Mock()
        session.get.return_value = response(status, b"")
        with pytest.raises(expected):
            BnmHttpClient(session=session).fetch_rates_xml(TARGET_DATE)


def test_http_client_rejects_empty_body() -> None:
    session = Mock()
    session.get.return_value = response(content=b" \n")
    with pytest.raises(InvalidSourceResponseError, match="Empty XML"):
        BnmHttpClient(session=session).fetch_rates_xml(TARGET_DATE)


@pytest.mark.parametrize(
    "network_error",
    [
        requests.Timeout("timeout"),
        requests.ConnectionError("offline"),
        requests.RequestException("request failure"),
    ],
)
def test_http_client_wraps_transport_errors(network_error: requests.RequestException) -> None:
    session = Mock()
    session.get.side_effect = network_error

    with pytest.raises(NetworkUnavailableError):
        BnmHttpClient(session=session).fetch_rates_xml(TARGET_DATE)
