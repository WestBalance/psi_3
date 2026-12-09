from __future__ import annotations

from collections.abc import Iterable
from datetime import date, datetime
from pathlib import Path
from typing import Any

import pytest
from src.application.container import ApplicationContainer, build_container
from src.domain.exceptions import NoPublishedRatesError
from src.domain.models import BNM_SOURCE_NAME, CacheEnvelope, RateSnapshot
from src.infrastructure.bnm_xml_parser import BnmXmlParser
from src.infrastructure.json_rate_cache import JsonRateCache

TODAY = date(2026, 12, 9)
FETCHED_AT = datetime(2026, 12, 9, 12, 0, 0)
FIXTURE_DIR = Path(__file__).parent / "fixtures" / "bnm"


class FakeClock:
    def __init__(
        self,
        today: date = TODAY,
        now: datetime = FETCHED_AT,
        monotonic: float = 0.0,
    ) -> None:
        self.current_date = today
        self.current_time = now
        self.monotonic_time = monotonic

    def today(self) -> date:
        return self.current_date

    def now(self) -> datetime:
        return self.current_time

    def monotonic(self) -> float:
        return self.monotonic_time

    def advance(self, seconds: float) -> None:
        self.monotonic_time += seconds


class RecordingLogger:
    def __init__(self) -> None:
        self.messages: list[tuple[str, str]] = []

    def info(self, message: str) -> None:
        self.messages.append(("info", message))

    def warning(self, message: str) -> None:
        self.messages.append(("warning", message))

    def error(self, message: str) -> None:
        self.messages.append(("error", message))


class SequenceHttpClient:
    def __init__(
        self,
        responses: Iterable[bytes | Exception] = (),
        clock: FakeClock | None = None,
    ) -> None:
        self.responses = list(responses)
        self.clock = clock
        self.calls: list[tuple[date, float | None]] = []

    def fetch_rates_xml(
        self,
        target_date: date,
        timeout_seconds: float | None = None,
    ) -> bytes:
        self.calls.append((target_date, timeout_seconds))
        if not self.responses:
            raise NoPublishedRatesError("No rates for requested date")
        response = self.responses.pop(0)
        if isinstance(response, Exception):
            raise response
        return response


class MemoryRateCache:
    def __init__(self, envelope: CacheEnvelope | None = None) -> None:
        self.envelope = envelope
        self.save_calls: list[CacheEnvelope] = []
        self.load_error: Exception | None = None
        self.save_error: Exception | None = None

    def load(self) -> CacheEnvelope | None:
        if self.load_error is not None:
            raise self.load_error
        return self.envelope

    def save(self, envelope: CacheEnvelope) -> None:
        if self.save_error is not None:
            raise self.save_error
        self.envelope = envelope
        self.save_calls.append(envelope)


class NeverUsedHttpClient:
    def fetch_rates_xml(
        self,
        target_date: date,
        timeout_seconds: float | None = None,
    ) -> bytes:
        raise AssertionError("This test must not make an HTTP request")


@pytest.fixture
def bnm_xml() -> bytes:
    return (FIXTURE_DIR / "rates_2026-12-09.xml").read_bytes()


@pytest.fixture
def empty_xml() -> bytes:
    return (FIXTURE_DIR / "empty.xml").read_bytes()


@pytest.fixture
def malformed_xml() -> bytes:
    return (FIXTURE_DIR / "malformed.xml").read_bytes()


@pytest.fixture
def missing_currency_xml() -> bytes:
    return (FIXTURE_DIR / "missing_currency.xml").read_bytes()


@pytest.fixture
def snapshot(bnm_xml: bytes) -> RateSnapshot:
    return BnmXmlParser().parse_rates(bnm_xml, TODAY, FETCHED_AT)


@pytest.fixture
def cache_envelope(snapshot: RateSnapshot) -> CacheEnvelope:
    return CacheEnvelope(
        schema_version=1,
        source=BNM_SOURCE_NAME,
        publication_date=snapshot.publication_date,
        fetched_at=snapshot.fetched_at,
        rates=snapshot.currencies,
    )


@pytest.fixture
def fake_clock() -> FakeClock:
    return FakeClock()


@pytest.fixture
def logger() -> RecordingLogger:
    return RecordingLogger()


@pytest.fixture
def application_container(tmp_path: Path, fake_clock: FakeClock, logger: RecordingLogger):
    return build_container(
        http_client=NeverUsedHttpClient(),
        xml_parser=BnmXmlParser(),
        rate_cache=JsonRateCache(tmp_path / "rates_cache.json"),
        clock=fake_clock,
        logger=logger,
    )


@pytest.fixture
def main_window(qtbot: Any, application_container: ApplicationContainer):
    from src.presentation.main_window import MainWindow
    from src.presentation.view_models.converter_view_model import ConverterViewModel
    from src.presentation.workers.rate_refresh_worker import RateRefreshController

    view_model = ConverterViewModel(application_container)
    refresh_controller = RateRefreshController(application_container.refresh_rates)
    window = MainWindow(view_model, refresh_controller, auto_refresh=False)
    qtbot.addWidget(window)
    window.show()
    return window
