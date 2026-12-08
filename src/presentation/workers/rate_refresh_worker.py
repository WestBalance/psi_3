"""Background Qt worker for non-blocking BNM exchange rate refresh."""

from __future__ import annotations

from PySide6.QtCore import QObject, QThread, Signal, Slot

from src.application.dtos import FreshnessKind, RatesRefreshOutcomeDTO, SourceStatus
from src.application.refresh_rates import RefreshRatesUseCase


class _RefreshWorkerTask(QObject):
    """Worker QObject executed inside a dedicated QThread."""

    completed = Signal(object)

    def __init__(self, refresh_use_case: RefreshRatesUseCase) -> None:
        super().__init__()
        self._refresh_use_case = refresh_use_case

    @Slot()
    def run(self) -> None:
        try:
            outcome = self._refresh_use_case.execute()
        except Exception as exc:  # Defensive boundary so worker thread never dies silently
            outcome = RatesRefreshOutcomeDTO(
                status=SourceStatus.ERROR,
                freshness=FreshnessKind.NONE,
                snapshot=None,
                is_online=False,
                status_message="Внутренняя ошибка обновления",
                error_message=f"Не удалось выполнить обновление курсов: {exc}",
            )
        self.completed.emit(outcome)


class RateRefreshController(QObject):
    """Manages single-flight QThread execution for BNM rate refresh."""

    finished = Signal(object)

    def __init__(
        self,
        refresh_use_case: RefreshRatesUseCase,
        parent: QObject | None = None,
    ) -> None:
        super().__init__(parent)
        self._refresh_use_case = refresh_use_case
        self._thread: QThread | None = None
        self._worker: _RefreshWorkerTask | None = None

    @property
    def is_running(self) -> bool:
        return self._thread is not None and self._thread.isRunning()

    def start(self) -> bool:
        """Start background refresh if no refresh worker is currently running."""
        if self.is_running:
            return False

        thread = QThread(self)
        worker = _RefreshWorkerTask(self._refresh_use_case)
        worker.moveToThread(thread)

        thread.started.connect(worker.run)
        worker.completed.connect(self._on_worker_completed)
        worker.completed.connect(thread.quit)
        thread.finished.connect(worker.deleteLater)
        thread.finished.connect(self._clear_references)
        thread.finished.connect(thread.deleteLater)

        self._thread = thread
        self._worker = worker
        thread.start()
        return True

    @Slot(object)
    def _on_worker_completed(self, outcome: RatesRefreshOutcomeDTO) -> None:
        self.finished.emit(outcome)

    @Slot()
    def _clear_references(self) -> None:
        self._worker = None
        self._thread = None

    def shutdown(self, timeout_ms: int = 2000) -> None:
        """Gracefully wait for active worker thread before application exit."""
        if self._thread is not None and self._thread.isRunning():
            self._thread.quit()
            self._thread.wait(timeout_ms)
