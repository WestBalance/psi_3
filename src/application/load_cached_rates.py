"""Use case for loading, validating, and explicitly confirming local rate cache."""

from __future__ import annotations

from src.application.dtos import FreshnessKind, RatesRefreshOutcomeDTO, SourceStatus
from src.domain.currency_catalog import resolve_currency_name_ru, resolve_flag_key
from src.domain.exceptions import CacheCorruptedError
from src.domain.models import MDL_CODE, CacheEnvelope, Currency, RateSnapshot
from src.domain.protocols import ClockProtocol, LoggerProtocol, RateCacheProtocol


def build_catalog_from_rates(envelope: CacheEnvelope) -> dict[str, Currency]:
    """Reconstruct Currency metadata catalog for a cached rate map."""
    catalog: dict[str, Currency] = {}
    for code, rate in envelope.rates.items():
        catalog[code] = Currency(
            code=code,
            name_ru=resolve_currency_name_ru(code),
            nominal=rate.nominal,
            is_mdl=(code == MDL_CODE),
            flag_key=resolve_flag_key(code),
        )
    return catalog


def envelope_to_snapshot(envelope: CacheEnvelope) -> RateSnapshot:
    """Convert a validated CacheEnvelope to an explicitly non-current RateSnapshot."""
    return RateSnapshot(
        source=envelope.source,
        fetched_at=envelope.fetched_at,
        publication_date=envelope.publication_date,
        is_current=False,
        currencies=envelope.rates,
        catalog=build_catalog_from_rates(envelope),
    )


class LoadCachedRatesUseCase:
    """Coordinates reading local cache and explicit stale-cache confirmation."""

    def __init__(
        self,
        cache: RateCacheProtocol,
        clock: ClockProtocol,
        logger: LoggerProtocol,
    ) -> None:
        self._cache = cache
        self._clock = clock
        self._logger = logger

    def check_available_cache(self) -> tuple[RateSnapshot | None, str | None]:
        """Inspect local cache safely without exposing damaged data as valid."""
        try:
            envelope = self._cache.load()
        except CacheCorruptedError as exc:
            self._logger.warning(f"Local cache is damaged: {exc}")
            return (
                None,
                "Локальный кэш курсов повреждён и недоступен для расчёта.",
            )
        if envelope is None:
            return None, None
        return envelope_to_snapshot(envelope), None

    def load_for_offline_prompt(self) -> RatesRefreshOutcomeDTO:
        """Prepare explicit user prompt outcome when cache exists offline."""
        snapshot, corruption_error = self.check_available_cache()
        if corruption_error is not None:
            return RatesRefreshOutcomeDTO(
                status=SourceStatus.ERROR,
                freshness=FreshnessKind.NONE,
                snapshot=None,
                is_online=False,
                status_message="Локальный кэш повреждён",
                error_message=corruption_error,
            )
        if snapshot is None:
            return RatesRefreshOutcomeDTO(
                status=SourceStatus.ERROR,
                freshness=FreshnessKind.NONE,
                snapshot=None,
                is_online=False,
                status_message="Нет сохранённых курсов",
                error_message=("Не удалось загрузить курсы BNM, а локальный кэш отсутствует."),
            )

        pub_str = snapshot.publication_date.strftime("%d.%m.%Y")
        return RatesRefreshOutcomeDTO(
            status=SourceStatus.CACHE_AVAILABLE,
            freshness=FreshnessKind.CACHED,
            snapshot=None,
            pending_cache_snapshot=snapshot,
            is_online=False,
            publication_date=snapshot.publication_date,
            fetched_at=snapshot.fetched_at,
            status_message=f"Доступен локальный кэш от {pub_str}",
            cache_warning=(
                f"Сеть недоступна. Доступен сохранённый кэш BNM за {pub_str}. "
                "Подтвердите использование этих данных для расчёта."
            ),
        )

    def confirm_cache_use(self, cached_snapshot: RateSnapshot) -> RatesRefreshOutcomeDTO:
        """Activate a previously validated cached snapshot with explicit stale marking."""
        pub_str = cached_snapshot.publication_date.strftime("%d.%m.%Y")
        today = self._clock.today()
        age_note = (
            "кэш за сегодняшнюю дату, требует онлайн-проверки"
            if cached_snapshot.publication_date == today
            else "данные из кэша (не являются актуальными за сегодня)"
        )
        return RatesRefreshOutcomeDTO(
            status=SourceStatus.READY,
            freshness=FreshnessKind.CACHED,
            snapshot=cached_snapshot,
            pending_cache_snapshot=None,
            is_online=False,
            publication_date=cached_snapshot.publication_date,
            fetched_at=cached_snapshot.fetched_at,
            status_message=f"Используется кэш от {pub_str}",
            cache_warning=f"Расчёт выполняется по сохранённому кэшу BNM от {pub_str} ({age_note}).",
        )
