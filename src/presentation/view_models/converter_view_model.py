"""Qt ViewModel decoupling Presentation widgets from Application use cases."""

from __future__ import annotations

from PySide6.QtCore import QObject, Signal

from src.application.container import ApplicationContainer
from src.application.convert_currency import extract_currency_options
from src.application.dtos import (
    ConversionOutcomeDTO,
    CurrencyOptionDTO,
    FreshnessKind,
    RatesRefreshOutcomeDTO,
    SourceStatus,
)
from src.domain.models import RateSnapshot


class ConverterViewModel(QObject):
    """Presentation state holder coordinating conversion, selection, and refresh states."""

    currencies_changed = Signal(list)
    selection_changed = Signal(str, str)
    conversion_changed = Signal(object)
    validation_changed = Signal(object)
    source_state_changed = Signal(object)
    loading_changed = Signal(bool)
    can_convert_changed = Signal(bool)

    def __init__(self, container: ApplicationContainer, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._container = container
        self._snapshot: RateSnapshot | None = None
        self._pending_cache_snapshot: RateSnapshot | None = None
        self._currency_options: list[CurrencyOptionDTO] = []
        self._raw_amount: str = "100"
        self._source_code: str = "EUR"
        self._target_code: str = "MDL"
        self._status: SourceStatus = SourceStatus.IDLE
        self._freshness: FreshnessKind = FreshnessKind.NONE
        self._is_loading: bool = False
        self._last_refresh_outcome: RatesRefreshOutcomeDTO = RatesRefreshOutcomeDTO(
            status=SourceStatus.IDLE,
            freshness=FreshnessKind.NONE,
            snapshot=None,
            is_online=False,
            status_message="Ожидание загрузки курсов BNM...",
        )

    @property
    def raw_amount(self) -> str:
        return self._raw_amount

    @property
    def source_code(self) -> str:
        return self._source_code

    @property
    def target_code(self) -> str:
        return self._target_code

    @property
    def is_loading(self) -> bool:
        return self._is_loading

    @property
    def status(self) -> SourceStatus:
        return self._status

    @property
    def freshness(self) -> FreshnessKind:
        return self._freshness

    @property
    def has_active_rates(self) -> bool:
        return self._snapshot is not None

    @property
    def currency_options(self) -> list[CurrencyOptionDTO]:
        return list(self._currency_options)

    def initialize_from_cache_check(self) -> None:
        """Inspect local cache at startup without auto-activating stale data silently."""
        cached_snapshot, corruption_error = (
            self._container.load_cached_rates.check_available_cache()
        )
        if corruption_error is not None:
            self._last_refresh_outcome = RatesRefreshOutcomeDTO(
                status=SourceStatus.ERROR,
                freshness=FreshnessKind.NONE,
                snapshot=None,
                is_online=False,
                status_message="Локальный кэш повреждён",
                error_message=corruption_error,
            )
            self._status = SourceStatus.ERROR
            self.source_state_changed.emit(self._last_refresh_outcome)
        elif cached_snapshot is not None:
            # Keep pending cache ready in case network refresh fails
            self._pending_cache_snapshot = cached_snapshot
        self._recompute_can_convert()

    def begin_refresh(self) -> bool:
        """Transition to Loading if not already refreshing; returns False if busy."""
        if self._is_loading:
            return False
        self._is_loading = True
        self._status = SourceStatus.LOADING
        self.loading_changed.emit(True)
        self.source_state_changed.emit(
            RatesRefreshOutcomeDTO(
                status=SourceStatus.LOADING,
                freshness=self._freshness,
                snapshot=self._snapshot,
                pending_cache_snapshot=self._pending_cache_snapshot,
                is_online=self._last_refresh_outcome.is_online,
                publication_date=self._last_refresh_outcome.publication_date,
                fetched_at=self._last_refresh_outcome.fetched_at,
                status_message="Загрузка официальных курсов BNM...",
            )
        )
        return True

    def apply_refresh_outcome(self, outcome: RatesRefreshOutcomeDTO) -> None:
        """Apply completed refresh result on the GUI thread."""
        self._is_loading = False
        self.loading_changed.emit(False)

        self._status = outcome.status
        self._last_refresh_outcome = outcome

        if outcome.snapshot is not None:
            self._snapshot = outcome.snapshot
            self._pending_cache_snapshot = None
            self._freshness = outcome.freshness
            self._update_currency_options()
        elif outcome.pending_cache_snapshot is not None:
            self._pending_cache_snapshot = outcome.pending_cache_snapshot
            if self._snapshot is None:
                self._freshness = outcome.freshness
        elif outcome.status == SourceStatus.ERROR and self._snapshot is None:
            self._freshness = FreshnessKind.NONE

        self.source_state_changed.emit(outcome)
        self._recompute_can_convert()
        if self._snapshot is not None and self.validate_current_amount() is None:
            self.convert()

    def confirm_pending_cache(self) -> None:
        """Explicitly activate offline cached rates after user confirmation."""
        if self._pending_cache_snapshot is None:
            return
        outcome = self._container.load_cached_rates.confirm_cache_use(self._pending_cache_snapshot)
        self.apply_refresh_outcome(outcome)

    def set_amount(self, raw_amount: str) -> None:
        """Update entered amount string, validate immediately, and update result."""
        self._raw_amount = raw_amount
        error = self.validate_current_amount()
        self.validation_changed.emit(error)
        self._recompute_can_convert()
        if error is None and self._snapshot is not None:
            self.convert()
        else:
            self.conversion_changed.emit(ConversionOutcomeDTO(is_valid=False, error_message=error))

    def set_source_currency(self, code: str) -> None:
        """Select source currency code and recalculate if input is valid."""
        normalized = code.strip().upper()
        if normalized == self._source_code:
            return
        self._source_code = normalized
        self.selection_changed.emit(self._source_code, self._target_code)
        self._recompute_can_convert()
        if self._snapshot is not None and self.validate_current_amount() is None:
            self.convert()

    def set_target_currency(self, code: str) -> None:
        """Select target currency code and recalculate if input is valid."""
        normalized = code.strip().upper()
        if normalized == self._target_code:
            return
        self._target_code = normalized
        self.selection_changed.emit(self._source_code, self._target_code)
        self._recompute_can_convert()
        if self._snapshot is not None and self.validate_current_amount() is None:
            self.convert()

    def swap_currencies(self) -> None:
        """Swap source and target currencies while preserving valid amount and recalculating."""
        self._source_code, self._target_code = self._target_code, self._source_code
        self.selection_changed.emit(self._source_code, self._target_code)
        self._recompute_can_convert()
        if self._snapshot is not None and self.validate_current_amount() is None:
            self.convert()

    def convert(self) -> ConversionOutcomeDTO:
        """Execute conversion use case and notify observers."""
        outcome = self._container.convert_currency.execute(
            raw_amount=self._raw_amount,
            source_code=self._source_code,
            target_code=self._target_code,
            snapshot=self._snapshot,
        )
        if outcome.is_valid:
            self.validation_changed.emit(None)
        else:
            self.validation_changed.emit(outcome.error_message)
        self.conversion_changed.emit(outcome)
        self._recompute_can_convert()
        return outcome

    def validate_current_amount(self) -> str | None:
        return self._container.convert_currency.validate_amount_only(self._raw_amount)

    def _can_convert(self) -> bool:
        if self._snapshot is None:
            return False
        if self.validate_current_amount() is not None:
            return False
        if self._source_code not in self._snapshot.currencies:
            return False
        return self._target_code in self._snapshot.currencies

    def _recompute_can_convert(self) -> None:
        self.can_convert_changed.emit(self._can_convert())

    def _update_currency_options(self) -> None:
        options = extract_currency_options(self._snapshot)
        self._currency_options = options
        available_codes = {opt.code for opt in options}

        if self._source_code not in available_codes and options:
            self._source_code = "EUR" if "EUR" in available_codes else options[0].code
        if self._target_code not in available_codes and options:
            self._target_code = "MDL" if "MDL" in available_codes else options[0].code

        self.currencies_changed.emit(options)
        self.selection_changed.emit(self._source_code, self._target_code)
