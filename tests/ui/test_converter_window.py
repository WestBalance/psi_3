from datetime import date
from time import perf_counter, sleep

import pytest
from PySide6.QtCore import Qt, QTimer
from src.application.container import build_container
from src.application.dtos import FreshnessKind, RatesRefreshOutcomeDTO, SourceStatus
from src.domain.exceptions import NetworkUnavailableError
from src.infrastructure.bnm_xml_parser import BnmXmlParser
from src.infrastructure.json_rate_cache import JsonRateCache
from src.presentation.main_window import MainWindow
from src.presentation.view_models.converter_view_model import ConverterViewModel
from src.presentation.workers.rate_refresh_worker import RateRefreshController
from tests.conftest import FakeClock, RecordingLogger


def activate_snapshot(window, snapshot) -> None:
    window._vm.apply_refresh_outcome(
        RatesRefreshOutcomeDTO(
            status=SourceStatus.READY,
            freshness=FreshnessKind.CURRENT,
            snapshot=snapshot,
            is_online=True,
            publication_date=snapshot.publication_date,
            fetched_at=snapshot.fetched_at,
            status_message="Курсы загружены",
        )
    )


def test_conversion_runs_only_after_button_click_and_renders_result(
    qtbot,
    main_window,
    snapshot,
) -> None:
    activate_snapshot(main_window, snapshot)
    conversions = []
    main_window._vm.conversion_changed.connect(conversions.append)

    main_window._amount_input.line_edit.setText("100")
    assert main_window._convert_button.isEnabled()
    assert conversions == []
    assert main_window._result_display.value_label.text() == "—"

    qtbot.mouseClick(main_window._convert_button, Qt.MouseButton.LeftButton)

    assert len(conversions) == 1
    assert conversions[0].is_valid is True
    assert main_window._result_display.value_label.text() == "1 950,00"
    assert main_window._rate_equation_label.text() == "1 EUR = 19,5000 MDL"
    assert "09.12.2026" in main_window._rate_meta_label.text()
    assert snapshot.source in main_window._rate_meta_label.text()


@pytest.mark.parametrize("value", ["", "0", "-1", "abc", "1.234", "1000000000"])
def test_invalid_amount_disables_button_and_shows_inline_error(
    main_window,
    snapshot,
    value: str,
) -> None:
    activate_snapshot(main_window, snapshot)
    main_window._amount_input.line_edit.setText(value)

    assert not main_window._convert_button.isEnabled()
    assert main_window._amount_input.error_label.isVisible()
    assert main_window._amount_input.error_label.text()


@pytest.mark.parametrize("value", ["0.01", "999999999.99", "1,25"])
def test_supported_boundaries_enable_conversion_button(
    main_window,
    snapshot,
    value: str,
) -> None:
    activate_snapshot(main_window, snapshot)
    main_window._amount_input.line_edit.setText(value)

    assert main_window._convert_button.isEnabled()
    assert not main_window._amount_input.error_label.isVisible()


def test_parameter_changes_clear_previous_result_and_same_currency_works(
    qtbot,
    main_window,
    snapshot,
) -> None:
    activate_snapshot(main_window, snapshot)
    main_window._amount_input.line_edit.setText("10.25")
    qtbot.mouseClick(main_window._convert_button, Qt.MouseButton.LeftButton)
    assert main_window._result_display.value_label.text() == "199,88"

    main_window._vm.set_target_currency("EUR")
    assert main_window._result_display.value_label.text() == "—"
    qtbot.mouseClick(main_window._convert_button, Qt.MouseButton.LeftButton)

    assert main_window._result_display.value_label.text() == "10,25"
    assert main_window._rate_equation_label.text() == "1 EUR = 1,0000 EUR"


def test_swap_changes_direction_without_automatic_conversion(
    qtbot,
    main_window,
    snapshot,
) -> None:
    activate_snapshot(main_window, snapshot)
    main_window._amount_input.line_edit.setText("10")
    qtbot.mouseClick(main_window._convert_button, Qt.MouseButton.LeftButton)
    main_window._swap_button.setEnabled(True)
    conversions = []
    main_window._vm.conversion_changed.connect(conversions.append)

    qtbot.mouseClick(main_window._swap_button, Qt.MouseButton.LeftButton)

    assert (main_window._vm.source_code, main_window._vm.target_code) == ("MDL", "EUR")
    assert main_window._result_display.value_label.text() == "—"
    assert conversions == []
    assert main_window._convert_button.isEnabled()


def test_cache_available_notification_requires_explicit_confirmation(
    qtbot,
    main_window,
    snapshot,
) -> None:
    main_window._vm._pending_cache_snapshot = snapshot
    main_window._vm.apply_refresh_outcome(
        RatesRefreshOutcomeDTO(
            status=SourceStatus.CACHE_AVAILABLE,
            freshness=FreshnessKind.CACHED,
            snapshot=None,
            pending_cache_snapshot=snapshot,
            is_online=False,
            publication_date=snapshot.publication_date,
            fetched_at=snapshot.fetched_at,
            status_message="Офлайн",
            cache_warning="Доступен локальный кэш",
        )
    )
    assert main_window._notification_banner.isVisible()
    assert main_window._notification_banner.action_button.text() == "Использовать кэш"

    qtbot.mouseClick(
        main_window._notification_banner.action_button,
        Qt.MouseButton.LeftButton,
    )

    assert main_window._vm.has_active_rates
    assert main_window._vm.freshness == FreshnessKind.CACHED
    assert main_window._vm.status == SourceStatus.READY


def test_refresh_loading_and_error_states_are_visible(main_window) -> None:
    assert main_window._vm.begin_refresh() is True
    assert main_window._refresh_button.text() == "Обновление..."
    assert not main_window._refresh_button.isEnabled()

    main_window._vm.apply_refresh_outcome(
        RatesRefreshOutcomeDTO(
            status=SourceStatus.ERROR,
            freshness=FreshnessKind.NONE,
            snapshot=None,
            is_online=False,
            status_message="Курсы недоступны",
            error_message="Сеть недоступна",
        )
    )

    assert main_window._refresh_button.text() == "Обновить"
    assert main_window._refresh_button.isEnabled()
    assert main_window._notification_banner.isVisible()
    assert main_window._notification_banner.message_label.text() == "Сеть недоступна"


def test_fallback_date_and_online_state_are_presented(main_window, snapshot) -> None:
    previous_date = date(2026, 12, 8)
    from dataclasses import replace

    old_snapshot = replace(
        snapshot,
        publication_date=previous_date,
        is_current=False,
        currencies={
            code: replace(rate, publication_date=previous_date)
            for code, rate in snapshot.currencies.items()
        },
    )
    main_window._vm.apply_refresh_outcome(
        RatesRefreshOutcomeDTO(
            status=SourceStatus.READY,
            freshness=FreshnessKind.PREVIOUS_DAY_FALLBACK,
            snapshot=old_snapshot,
            is_online=True,
            publication_date=previous_date,
            fetched_at=snapshot.fetched_at,
            status_message="Последний доступный курс",
            cache_warning="Сегодня публикации нет",
        )
    )

    assert main_window._notification_banner.isVisible()
    assert main_window._notification_banner.title_label.text() == (
        "Использован последний доступный курс"
    )


@pytest.mark.parametrize(
    ("amount", "expected"),
    [
        ("0.01", "0,20"),
        ("0.02", "0,39"),
        ("0.05", "0,98"),
        ("0.1", "1,95"),
        ("0.25", "4,88"),
        ("0.5", "9,75"),
        ("1", "19,50"),
        ("1.23", "23,99"),
        ("2.5", "48,75"),
        ("5.55", "108,23"),
        ("10", "195,00"),
        ("12.34", "240,63"),
        ("20", "390,00"),
        ("25.55", "498,23"),
        ("50.55", "985,73"),
        ("99.99", "1 949,81"),
        ("100", "1 950,00"),
        ("125.5", "2 447,25"),
        ("999.99", "19 499,81"),
        ("999999999.99", "19 499 999 999,81"),
    ],
)
def test_sc008_primary_conversion_succeeds_on_first_attempt(
    qtbot,
    main_window,
    snapshot,
    amount: str,
    expected: str,
) -> None:
    activate_snapshot(main_window, snapshot)
    main_window._amount_input.line_edit.setText(amount)

    assert main_window._convert_button.isEnabled()
    qtbot.mouseClick(main_window._convert_button, Qt.MouseButton.LeftButton)

    assert main_window._result_display.value_label.text() == expected


def test_window_keeps_primary_controls_available_at_supported_sizes(
    main_window,
    snapshot,
) -> None:
    activate_snapshot(main_window, snapshot)

    for width, height in ((480, 600), (640, 640), (960, 800)):
        main_window.resize(width, height)
        main_window.update()
        assert main_window._convert_button.isVisible()
        assert main_window._amount_input.line_edit.isVisible()
        assert main_window._source_selector._button.isVisible()
        assert main_window._target_selector._button.isVisible()


def test_sc004_repeated_offline_refresh_keeps_gui_responsive(
    qtbot,
    tmp_path,
) -> None:
    class DelayedOfflineClient:
        def fetch_rates_xml(self, target_date, timeout_seconds=None):
            sleep(0.01)
            raise NetworkUnavailableError("simulated offline")

    container = build_container(
        http_client=DelayedOfflineClient(),
        xml_parser=BnmXmlParser(),
        rate_cache=JsonRateCache(tmp_path / "offline-cache.json"),
        clock=FakeClock(),
        logger=RecordingLogger(),
    )
    controller = RateRefreshController(container.refresh_rates)
    window = MainWindow(ConverterViewModel(container), controller, auto_refresh=False)
    qtbot.addWidget(window)
    window.show()

    gui_ticks: list[float] = []
    timer = QTimer(window)
    timer.setInterval(5)
    timer.timeout.connect(lambda: gui_ticks.append(perf_counter()))
    timer.start()

    for _ in range(20):
        qtbot.waitUntil(lambda: controller._thread is None, timeout=1000)
        assert window._refresh_button.isEnabled()
        started = perf_counter()
        with qtbot.waitSignal(controller.finished, timeout=1000) as signal:
            qtbot.mouseClick(window._refresh_button, Qt.MouseButton.LeftButton)
        elapsed = perf_counter() - started

        assert signal.args[0].status == SourceStatus.ERROR
        assert elapsed < 1.0
        qtbot.waitUntil(lambda: controller._thread is None, timeout=1000)

    timer.stop()
    assert len(gui_ticks) >= 20
    assert window._notification_banner.isVisible()
