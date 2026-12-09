from datetime import timedelta
from pathlib import Path

from src.application.dtos import FreshnessKind, SourceStatus
from src.application.refresh_rates import OPERATION_BUDGET_SECONDS, RefreshRatesUseCase
from src.domain.exceptions import (
    CacheCorruptedError,
    NetworkUnavailableError,
    NoPublishedRatesError,
)
from src.infrastructure.bnm_xml_parser import BnmXmlParser
from src.infrastructure.json_rate_cache import JsonRateCache
from tests.conftest import MemoryRateCache, SequenceHttpClient


def test_refresh_returns_current_rates_and_persists_cache(
    bnm_xml,
    fake_clock,
    logger,
) -> None:
    cache = MemoryRateCache()
    client = SequenceHttpClient([bnm_xml])
    use_case = RefreshRatesUseCase(client, BnmXmlParser(), cache, fake_clock, logger)

    outcome = use_case.execute()

    assert outcome.status == SourceStatus.READY
    assert outcome.freshness == FreshnessKind.CURRENT
    assert outcome.snapshot.is_current is True
    assert outcome.is_online is True
    assert len(cache.save_calls) == 1
    assert client.calls[0][0] == fake_clock.today()
    assert client.calls[0][1] <= 8.0


def test_refresh_falls_back_to_previous_published_date(
    bnm_xml,
    fake_clock,
    logger,
) -> None:
    old_date_xml = bnm_xml.replace(b"09.12.2026", b"08.12.2026")
    client = SequenceHttpClient([NoPublishedRatesError("weekend"), old_date_xml])
    use_case = RefreshRatesUseCase(client, BnmXmlParser(), MemoryRateCache(), fake_clock, logger)

    outcome = use_case.execute()

    assert [call[0] for call in client.calls] == [
        fake_clock.today(),
        fake_clock.today() - timedelta(days=1),
    ]
    assert outcome.status == SourceStatus.READY
    assert outcome.freshness == FreshnessKind.PREVIOUS_DAY_FALLBACK
    assert outcome.snapshot.is_current is False
    assert outcome.publication_date == fake_clock.today() - timedelta(days=1)
    assert "не опубликован" in outcome.cache_warning


def test_refresh_stops_after_network_error_and_offers_cache(
    cache_envelope,
    fake_clock,
    logger,
) -> None:
    client = SequenceHttpClient([NetworkUnavailableError("offline")])
    use_case = RefreshRatesUseCase(
        client,
        BnmXmlParser(),
        MemoryRateCache(cache_envelope),
        fake_clock,
        logger,
    )

    outcome = use_case.execute()

    assert len(client.calls) == 1
    assert outcome.status == SourceStatus.CACHE_AVAILABLE
    assert outcome.freshness == FreshnessKind.CACHED
    assert outcome.pending_cache_snapshot.publication_date == cache_envelope.publication_date
    assert outcome.is_online is False
    assert "Использовать кэш" in outcome.cache_warning


def test_refresh_returns_error_when_network_and_cache_are_unavailable(
    fake_clock,
    logger,
) -> None:
    client = SequenceHttpClient([NetworkUnavailableError("offline")])
    outcome = RefreshRatesUseCase(
        client,
        BnmXmlParser(),
        MemoryRateCache(),
        fake_clock,
        logger,
    ).execute()

    assert outcome.status == SourceStatus.ERROR
    assert outcome.snapshot is None
    assert "кэш курсов отсутствует" in outcome.error_message


def test_refresh_returns_cached_rates_when_no_publication_in_fallback_window(
    cache_envelope,
    fake_clock,
    logger,
) -> None:
    client = SequenceHttpClient()
    outcome = RefreshRatesUseCase(
        client,
        BnmXmlParser(),
        MemoryRateCache(cache_envelope),
        fake_clock,
        logger,
    ).execute()

    assert len(client.calls) == 15
    assert client.calls[0][0] == fake_clock.today()
    assert client.calls[-1][0] == fake_clock.today() - timedelta(days=14)
    assert outcome.status == SourceStatus.CACHE_AVAILABLE
    assert outcome.is_online is True


def test_refresh_reports_exhausted_fallback_without_cache(fake_clock, logger) -> None:
    outcome = RefreshRatesUseCase(
        SequenceHttpClient(),
        BnmXmlParser(),
        MemoryRateCache(),
        fake_clock,
        logger,
    ).execute()

    assert outcome.status == SourceStatus.ERROR
    assert "14 календарных дней" in outcome.error_message


def test_refresh_stops_when_global_time_budget_expires(fake_clock, logger, bnm_xml) -> None:
    class BudgetClient(SequenceHttpClient):
        def fetch_rates_xml(self, target_date, timeout_seconds=None):
            self.calls.append((target_date, timeout_seconds))
            fake_clock.advance(OPERATION_BUDGET_SECONDS)
            raise NoPublishedRatesError("no publication")

    client = BudgetClient()
    outcome = RefreshRatesUseCase(
        client,
        BnmXmlParser(),
        MemoryRateCache(),
        fake_clock,
        logger,
    ).execute()

    assert len(client.calls) == 1
    assert outcome.status == SourceStatus.ERROR
    assert "30-секундный" in outcome.error_message
    assert logger.messages[-1][0] == "warning"


def test_refresh_does_not_replace_cache_after_invalid_response(
    tmp_path: Path,
    cache_envelope,
    fake_clock,
    logger,
) -> None:
    cache = JsonRateCache(tmp_path / "rates.json")
    cache.save(cache_envelope)
    before = cache.load()
    client = SequenceHttpClient([b"<not-xml>"])

    outcome = RefreshRatesUseCase(client, BnmXmlParser(), cache, fake_clock, logger).execute()

    assert outcome.status == SourceStatus.CACHE_AVAILABLE
    assert outcome.error_message is not None
    assert cache.load() == before


def test_refresh_returns_error_for_invalid_response_without_cache(fake_clock, logger) -> None:
    outcome = RefreshRatesUseCase(
        SequenceHttpClient([b"<not-xml>"]),
        BnmXmlParser(),
        MemoryRateCache(),
        fake_clock,
        logger,
    ).execute()

    assert outcome.status == SourceStatus.ERROR
    assert outcome.is_online is True
    assert "повреждён" in outcome.error_message
    assert logger.messages[-1][0] == "error"


def test_refresh_still_uses_rates_when_cache_save_fails(bnm_xml, fake_clock, logger) -> None:
    cache = MemoryRateCache()
    cache.save_error = OSError("disk full")
    outcome = RefreshRatesUseCase(
        SequenceHttpClient([bnm_xml]),
        BnmXmlParser(),
        cache,
        fake_clock,
        logger,
    ).execute()

    assert outcome.status == SourceStatus.READY
    assert logger.messages[-1][0] == "warning"


def test_refresh_handles_corrupted_cache_when_network_fails(fake_clock, logger) -> None:
    class BrokenCache(MemoryRateCache):
        def load(self):
            raise CacheCorruptedError("damaged cache")

    outcome = RefreshRatesUseCase(
        SequenceHttpClient([NetworkUnavailableError("offline")]),
        BnmXmlParser(),
        BrokenCache(),
        fake_clock,
        logger,
    ).execute()

    assert outcome.status == SourceStatus.ERROR
    assert "Локальный кэш" in outcome.error_message
