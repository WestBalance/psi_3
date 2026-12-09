from datetime import date

from src.application.dtos import FreshnessKind, SourceStatus
from src.application.load_cached_rates import (
    LoadCachedRatesUseCase,
    build_catalog_from_rates,
    envelope_to_snapshot,
)
from src.domain.exceptions import CacheCorruptedError


def test_load_cache_builds_snapshot_and_catalog(cache_envelope) -> None:
    snapshot = envelope_to_snapshot(cache_envelope)
    catalog = build_catalog_from_rates(cache_envelope)

    assert snapshot.is_current is False
    assert snapshot.source == cache_envelope.source
    assert snapshot.catalog["EUR"].name_ru == "Евро"
    assert catalog["MDL"].is_mdl is True
    assert catalog["JPY"].nominal == 100


def test_cache_loader_returns_none_without_error_for_missing_cache(
    fake_clock,
    logger,
) -> None:
    class EmptyCache:
        def load(self):
            return None

    loader = LoadCachedRatesUseCase(EmptyCache(), fake_clock, logger)

    assert loader.check_available_cache() == (None, None)
    outcome = loader.load_for_offline_prompt()
    assert outcome.status == SourceStatus.ERROR
    assert "отсутствует" in outcome.error_message


def test_cache_loader_handles_corruption_and_logs_warning(fake_clock, logger) -> None:
    class CorruptCache:
        def load(self):
            raise CacheCorruptedError("bad json")

    loader = LoadCachedRatesUseCase(CorruptCache(), fake_clock, logger)

    snapshot, error = loader.check_available_cache()
    outcome = loader.load_for_offline_prompt()

    assert snapshot is None
    assert "повреждён" in error
    assert outcome.status == SourceStatus.ERROR
    assert "повреждён" in outcome.error_message
    assert logger.messages[0][0] == "warning"


def test_cache_loader_prompts_for_confirmation_and_marks_stale(
    cache_envelope,
    fake_clock,
    logger,
) -> None:
    class ExistingCache:
        def load(self):
            return cache_envelope

    loader = LoadCachedRatesUseCase(ExistingCache(), fake_clock, logger)
    prompt = loader.load_for_offline_prompt()
    confirmed = loader.confirm_cache_use(prompt.pending_cache_snapshot)

    assert prompt.status == SourceStatus.CACHE_AVAILABLE
    assert prompt.freshness == FreshnessKind.CACHED
    assert prompt.pending_cache_snapshot.publication_date == cache_envelope.publication_date
    assert confirmed.status == SourceStatus.READY
    assert confirmed.snapshot.is_current is False
    assert confirmed.pending_cache_snapshot is None
    assert confirmed.is_online is False
    assert confirmed.publication_date == date(2026, 12, 9)
    assert "сегодняшнюю дату" in confirmed.cache_warning


def test_cache_loader_notes_same_day_cache_is_not_verified(
    cache_envelope,
    fake_clock,
    logger,
) -> None:
    snapshot = envelope_to_snapshot(cache_envelope)
    fake_clock.current_date = snapshot.publication_date

    outcome = LoadCachedRatesUseCase(object(), fake_clock, logger).confirm_cache_use(snapshot)

    assert "требует онлайн-проверки" in outcome.cache_warning
