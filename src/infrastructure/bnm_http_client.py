"""HTTP client for fetching official BNM exchange rate XML payloads."""

from __future__ import annotations

from datetime import date

import requests

from src.domain.exceptions import (
    InvalidSourceResponseError,
    NetworkUnavailableError,
    NoPublishedRatesError,
)

BNM_XML_ENDPOINT = "https://www.bnm.md/en/official_exchange_rates"
CONNECT_TIMEOUT_SECONDS = 3.0
READ_TIMEOUT_SECONDS = 5.0


class BnmHttpClient:
    """Requests-based HTTP client honoring BNM endpoint and timeout budgets."""

    def __init__(
        self,
        endpoint: str = BNM_XML_ENDPOINT,
        session: requests.Session | None = None,
    ) -> None:
        self._endpoint = endpoint
        self._session = session or requests.Session()

    def fetch_rates_xml(self, target_date: date, timeout_seconds: float | None = None) -> bytes:
        """Fetch raw BNM XML bytes for `target_date` (DD.MM.YYYY)."""
        formatted_date = target_date.strftime("%d.%m.%Y")
        connect_timeout = CONNECT_TIMEOUT_SECONDS
        read_timeout = READ_TIMEOUT_SECONDS
        if timeout_seconds is not None:
            bounded = float(timeout_seconds)
            if bounded <= 0:
                raise NetworkUnavailableError("No time remains in the BNM request budget.")
            connect_timeout = min(connect_timeout, bounded / 2)
            read_timeout = min(read_timeout, bounded - connect_timeout)

        try:
            response = self._session.get(
                self._endpoint,
                params={"get_xml": "1", "date": formatted_date},
                timeout=(connect_timeout, read_timeout),
                headers={"Accept": "application/xml, text/xml;q=0.9"},
            )
        except (requests.Timeout, requests.ConnectionError) as exc:
            raise NetworkUnavailableError(
                f"Transport failure requesting BNM rates for {formatted_date}: {exc}"
            ) from exc
        except requests.RequestException as exc:
            raise NetworkUnavailableError(
                f"HTTP request error requesting BNM rates for {formatted_date}: {exc}"
            ) from exc

        if response.status_code == 404:
            raise NoPublishedRatesError(f"BNM returned HTTP 404 for {formatted_date}")

        if response.status_code >= 500:
            raise NetworkUnavailableError(
                f"BNM server returned HTTP {response.status_code} for {formatted_date}"
            )

        if response.status_code != 200:
            raise InvalidSourceResponseError(
                f"Unexpected HTTP status {response.status_code} from BNM for {formatted_date}"
            )

        payload = response.content
        if not payload or not payload.strip():
            raise InvalidSourceResponseError(
                f"Empty XML response body from BNM for {formatted_date}"
            )

        return payload
