"""Use case for refreshing official BNM rates with bounded fallback and cache protection."""

from __future__ import annotations

from datetime import timedelta

from src.application.dtos import FreshnessKind, RatesRefreshOutcomeDTO, SourceStatus
from src.application.load_cached_rates import LoadCachedRatesUseCase
from src.domain.exceptions import (
    InvalidSourceResponseError,
    NetworkUnavailableError,
    NoPublishedRatesError,
)
from src.domain.models import SUPPORTED_CACHE_SCHEMA_VERSION, CacheEnvelope, RateSnapshot
from src.domain.protocols import (
    ClockProtocol,
    LoggerProtocol,
    RateCacheProtocol,
    RatesHttpClientProtocol,
    XmlRatesParserProtocol,
)

MAX_FALLBACK_CALENDAR_DAYS = 14
OPERATION_BUDGET_SECONDS = 30.0
REQUEST_TIMEOUT_CAP_SECONDS = 8.0


class RefreshRatesUseCase:
    """Coordinates BNM XML fetch, 14-day bounded fallback, and atomic cache updates."""

    def __init__(
        self,
        http_client: RatesHttpClientProtocol,
        parser: XmlRatesParserProtocol,
        cache: RateCacheProtocol,
        clock: ClockProtocol,
        logger: LoggerProtocol,
        cache_loader: LoadCachedRatesUseCase | None = None,
    ) -> None:
        self._http_client = http_client
        self._parser = parser
        self._cache = cache
        self._clock = clock
        self._logger = logger
        self._cache_loader = cache_loader or LoadCachedRatesUseCase(cache, clock, logger)

    def execute(self) -> RatesRefreshOutcomeDTO:
        """Fetch today's BNM rates or up to 14 prior calendar days within 30s budget."""
        requested_date = self._clock.today()
        deadline = self._clock.monotonic() + OPERATION_BUDGET_SECONDS
        last_invalid_error: str | None = None

        for day_offset in range(MAX_FALLBACK_CALENDAR_DAYS + 1):
            remaining = deadline - self._clock.monotonic()
            if remaining <= 0:
                self._logger.warning("BNM refresh 30-second operation budget reached.")
                return self._handle_network_or_budget_failure(
                    "Превышен 30-секундный лимит ожидания ответа от BNM."
                )

            candidate_date = requested_date - timedelta(days=day_offset)
            try:
                raw_xml = self._http_client.fetch_rates_xml(
                    candidate_date,
                    timeout_seconds=min(REQUEST_TIMEOUT_CAP_SECONDS, remaining),
                )
                fetched_at = self._clock.now()
                snapshot = self._parser.parse_rates(
                    raw_xml=raw_xml,
                    requested_date=requested_date,
                    fetched_at=fetched_at,
                )
            except NetworkUnavailableError as exc:
                self._logger.warning(f"Network error fetching BNM rates: {exc}")
                return self._handle_network_or_budget_failure(
                    "Не удалось подключиться к серверу BNM. Проверьте интернет-соединение."
                )
            except NoPublishedRatesError:
                self._logger.info(
                    f"No BNM publication found for {candidate_date.strftime('%d.%m.%Y')}"
                )
                continue
            except InvalidSourceResponseError as exc:
                self._logger.error(f"Invalid BNM XML response: {exc}")
                last_invalid_error = (
                    "Ответ BNM повреждён или содержит некорректные данные. "
                    "Локальный кэш не изменён."
                )
                return self._handle_invalid_response(last_invalid_error)

            return self._persist_and_build_success(
                snapshot=snapshot,
                requested_date=requested_date,
                used_fallback=(day_offset > 0 or snapshot.publication_date != requested_date),
            )

        return self._handle_exhausted_fallback()

    def _persist_and_build_success(
        self,
        snapshot: RateSnapshot,
        requested_date,
        used_fallback: bool,
    ) -> RatesRefreshOutcomeDTO:
        is_exact_current = (not used_fallback) and (snapshot.publication_date == requested_date)
        normalized_snapshot = RateSnapshot(
            source=snapshot.source,
            fetched_at=snapshot.fetched_at,
            publication_date=snapshot.publication_date,
            is_current=is_exact_current,
            currencies=snapshot.currencies,
            catalog=snapshot.catalog,
        )

        envelope = CacheEnvelope(
            schema_version=SUPPORTED_CACHE_SCHEMA_VERSION,
            source=normalized_snapshot.source,
            publication_date=normalized_snapshot.publication_date,
            fetched_at=normalized_snapshot.fetched_at,
            rates=normalized_snapshot.currencies,
        )
        try:
            self._cache.save(envelope)
        except OSError as exc:
            self._logger.warning(f"Failed to persist rate cache atomically: {exc}")

        pub_str = normalized_snapshot.publication_date.strftime("%d.%m.%Y")
        if is_exact_current:
            return RatesRefreshOutcomeDTO(
                status=SourceStatus.READY,
                freshness=FreshnessKind.CURRENT,
                snapshot=normalized_snapshot,
                is_online=True,
                publication_date=normalized_snapshot.publication_date,
                fetched_at=normalized_snapshot.fetched_at,
                status_message=f"Актуальный курс BNM за {pub_str}",
            )

        return RatesRefreshOutcomeDTO(
            status=SourceStatus.READY,
            freshness=FreshnessKind.PREVIOUS_DAY_FALLBACK,
            snapshot=normalized_snapshot,
            is_online=True,
            publication_date=normalized_snapshot.publication_date,
            fetched_at=normalized_snapshot.fetched_at,
            status_message=f"Последний доступный курс от {pub_str} (за сегодня не опубликован)",
            cache_warning=(
                f"На текущую дату ({requested_date.strftime('%d.%m.%Y')}) курс BNM не "
                f"опубликован. Применён последний доступный курс от {pub_str}."
            ),
        )

    def _handle_network_or_budget_failure(self, reason: str) -> RatesRefreshOutcomeDTO:
        cached_snapshot, corruption_error = self._cache_loader.check_available_cache()
        if cached_snapshot is not None:
            pub_str = cached_snapshot.publication_date.strftime("%d.%m.%Y")
            return RatesRefreshOutcomeDTO(
                status=SourceStatus.CACHE_AVAILABLE,
                freshness=FreshnessKind.CACHED,
                snapshot=None,
                pending_cache_snapshot=cached_snapshot,
                is_online=False,
                publication_date=cached_snapshot.publication_date,
                fetched_at=cached_snapshot.fetched_at,
                status_message=f"Офлайн · доступен кэш от {pub_str}",
                error_message=None,
                cache_warning=(
                    f"{reason} Доступен сохранённый кэш BNM за {pub_str}. "
                    "Нажмите «Использовать кэш», чтобы продолжить расчёты по этим курсам."
                ),
            )

        combined_error = reason
        if corruption_error:
            combined_error = f"{reason} {corruption_error}"
        else:
            combined_error = f"{reason} Локальный кэш курсов отсутствует."

        return RatesRefreshOutcomeDTO(
            status=SourceStatus.ERROR,
            freshness=FreshnessKind.NONE,
            snapshot=None,
            is_online=False,
            status_message="Курсы недоступны",
            error_message=combined_error,
        )

    def _handle_invalid_response(self, reason: str) -> RatesRefreshOutcomeDTO:
        cached_snapshot, _ = self._cache_loader.check_available_cache()
        if cached_snapshot is not None:
            pub_str = cached_snapshot.publication_date.strftime("%d.%m.%Y")
            return RatesRefreshOutcomeDTO(
                status=SourceStatus.CACHE_AVAILABLE,
                freshness=FreshnessKind.CACHED,
                snapshot=None,
                pending_cache_snapshot=cached_snapshot,
                is_online=True,
                publication_date=cached_snapshot.publication_date,
                fetched_at=cached_snapshot.fetched_at,
                status_message=f"Ошибка ответа BNM · доступен кэш от {pub_str}",
                error_message=reason,
                cache_warning=(
                    f"{reason} Вы можете использовать последний проверенный кэш от {pub_str}."
                ),
            )

        return RatesRefreshOutcomeDTO(
            status=SourceStatus.ERROR,
            freshness=FreshnessKind.NONE,
            snapshot=None,
            is_online=True,
            status_message="Некорректный ответ BNM",
            error_message=reason,
        )

    def _handle_exhausted_fallback(self) -> RatesRefreshOutcomeDTO:
        msg = (
            f"Официальный курс BNM не найден ни за сегодня, ни за предыдущие "
            f"{MAX_FALLBACK_CALENDAR_DAYS} календарных дней."
        )
        cached_snapshot, corruption_error = self._cache_loader.check_available_cache()
        if cached_snapshot is not None:
            pub_str = cached_snapshot.publication_date.strftime("%d.%m.%Y")
            return RatesRefreshOutcomeDTO(
                status=SourceStatus.CACHE_AVAILABLE,
                freshness=FreshnessKind.CACHED,
                snapshot=None,
                pending_cache_snapshot=cached_snapshot,
                is_online=True,
                publication_date=cached_snapshot.publication_date,
                fetched_at=cached_snapshot.fetched_at,
                status_message=f"Публикации не найдены · есть кэш от {pub_str}",
                cache_warning=f"{msg} Доступен сохранённый кэш от {pub_str}.",
            )

        if corruption_error:
            msg = f"{msg} {corruption_error}"
        return RatesRefreshOutcomeDTO(
            status=SourceStatus.ERROR,
            freshness=FreshnessKind.NONE,
            snapshot=None,
            is_online=True,
            status_message="Курсы не найдены",
            error_message=msg,
        )
