from datetime import timedelta
from pathlib import Path

from src.application.dtos import FreshnessKind, SourceStatus
from src.application.load_cached_rates import LoadCachedRatesUseCase
from src.application.refresh_rates import RefreshRatesUseCase
from src.domain.exceptions import (
    NetworkUnavailableError,
    NoPublishedRatesError,
)
from src.infrastructure.bnm_xml_parser import BnmXmlParser
from src.infrastructure.json_rate_cache import JsonRateCache
from tests.conftest import FakeClock, RecordingLogger, SequenceHttpClient


def test_refresh_fallback_and_persistent_cache_survive_a_new_cache_instance(
    tmp_path: Path,
    bnm_xml: bytes,
) -> None:
    current_day = FakeClock()
    prior_xml = bnm_xml.replace(b"09.12.2026", b"08.12.2026")
    cache_path = tmp_path / "persistent-rates.json"
    first_cache = JsonRateCache(cache_path)
    client = SequenceHttpClient([NoPublishedRatesError("holiday"), prior_xml])

    outcome = RefreshRatesUseCase(
        client,
        BnmXmlParser(),
        first_cache,
        current_day,
        RecordingLogger(),
    ).execute()

    restored = JsonRateCache(cache_path).load()

    assert outcome.freshness == FreshnessKind.PREVIOUS_DAY_FALLBACK
    assert outcome.publication_date == current_day.today() - timedelta(days=1)
    assert restored.publication_date == outcome.publication_date
    assert (
        restored.rates["EUR"].normalized_rate == outcome.snapshot.currencies["EUR"].normalized_rate
    )


def test_offline_refresh_prompts_then_explicitly_uses_persistent_cache(
    tmp_path: Path,
    cache_envelope,
    fake_clock,
    logger,
) -> None:
    path = tmp_path / "offline-cache.json"
    JsonRateCache(path).save(cache_envelope)
    cache = JsonRateCache(path)
    client = SequenceHttpClient([NetworkUnavailableError("offline")])
    outcome = RefreshRatesUseCase(
        client,
        BnmXmlParser(),
        cache,
        fake_clock,
        logger,
    ).execute()

    assert outcome.status == SourceStatus.CACHE_AVAILABLE
    activated = LoadCachedRatesUseCase(cache, fake_clock, logger).confirm_cache_use(
        outcome.pending_cache_snapshot
    )
    assert activated.status == SourceStatus.READY
    assert activated.freshness == FreshnessKind.CACHED
    assert activated.snapshot.is_current is False


def test_no_publication_search_is_bounded_to_today_plus_fourteen_days(
    tmp_path: Path,
    fake_clock,
    logger,
) -> None:
    client = SequenceHttpClient()
    outcome = RefreshRatesUseCase(
        client,
        BnmXmlParser(),
        JsonRateCache(tmp_path / "unused-cache.json"),
        fake_clock,
        logger,
    ).execute()

    assert len(client.calls) == 15
    assert client.calls[-1][0] == fake_clock.today() - timedelta(days=14)
    assert outcome.status == SourceStatus.ERROR


def test_corrupt_persistent_cache_is_not_used_after_network_failure(
    tmp_path: Path,
    fake_clock,
    logger,
) -> None:
    cache_path = tmp_path / "corrupt-cache.json"
    cache_path.write_text("{bad json", encoding="utf-8")
    outcome = RefreshRatesUseCase(
        SequenceHttpClient([NetworkUnavailableError("offline")]),
        BnmXmlParser(),
        JsonRateCache(cache_path),
        fake_clock,
        logger,
    ).execute()

    assert outcome.status == SourceStatus.ERROR
    assert outcome.snapshot is None
    assert "повреждён" in outcome.error_message
