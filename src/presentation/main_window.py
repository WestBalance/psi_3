"""Main desktop window for CurrencyFlow."""

from __future__ import annotations

from PySide6.QtCore import Qt, QTimer, Slot
from PySide6.QtGui import QCloseEvent
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from src.application.dtos import (
    ConversionOutcomeDTO,
    CurrencyOptionDTO,
    FreshnessKind,
    RatesRefreshOutcomeDTO,
    SourceStatus,
)
from src.presentation.styles.tokens import COMPONENTS
from src.presentation.view_models.converter_view_model import ConverterViewModel
from src.presentation.widgets.actions import ConvertButton, RefreshButton, SwapButton
from src.presentation.widgets.currency_selector import CurrencySelector
from src.presentation.widgets.money_display import AmountInputWidget, ResultDisplayWidget
from src.presentation.widgets.notification import NotificationBanner
from src.presentation.widgets.status_indicators import FooterStatusWidget, FreshnessBadge
from src.presentation.widgets.svg_helpers import load_action_icon
from src.presentation.workers.rate_refresh_worker import RateRefreshController


def _make_hairline(parent: QWidget) -> QFrame:
    line = QFrame(parent)
    line.setFixedHeight(1)
    line.setStyleSheet("background-color: #1E293B; border: none;")
    return line


class MainWindow(QMainWindow):
    """Commercial-grade dark-themed currency converter main window."""

    def __init__(
        self,
        view_model: ConverterViewModel,
        refresh_controller: RateRefreshController,
        auto_refresh: bool = True,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._vm = view_model
        self._refresh_controller = refresh_controller
        self._banner_action_mode: str | None = None

        self.setWindowTitle("CurrencyFlow — Конвертер валют BNM")
        self.setWindowIcon(load_action_icon("app_logo", 64))
        self.setMinimumSize(COMPONENTS.window_min_width, COMPONENTS.window_min_height)
        self.resize(COMPONENTS.window_default_width, COMPONENTS.window_default_height)

        self._build_ui()
        self._connect_signals()

        self._vm.initialize_from_cache_check()
        self._amount_input.set_text(self._vm.raw_amount)
        self._source_selector.set_selected_code(self._vm.source_code)
        self._target_selector.set_selected_code(self._vm.target_code)
        self._result_display.set_currency_code(self._vm.target_code)

        if auto_refresh:
            QTimer.singleShot(50, self.trigger_refresh)

    def _build_ui(self) -> None:
        scroll = QScrollArea(self)
        scroll.setObjectName("MainScrollArea")
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setCentralWidget(scroll)

        viewport = QWidget(scroll)
        viewport.setObjectName("MainCanvas")
        scroll.setWidget(viewport)

        outer_layout = QHBoxLayout(viewport)
        outer_layout.setContentsMargins(16, 16, 16, 14)
        outer_layout.setSpacing(0)

        outer_layout.addStretch(1)

        content_col = QWidget(viewport)
        content_col.setMaximumWidth(COMPONENTS.content_max_width)
        content_col.setMinimumWidth(430)
        outer_layout.addWidget(content_col, 100)

        outer_layout.addStretch(1)

        main_layout = QVBoxLayout(content_col)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(12)

        # Header
        header_row = QHBoxLayout()
        header_row.setContentsMargins(2, 0, 2, 2)
        header_row.setSpacing(10)

        logo_label = QLabel(content_col)
        logo_label.setFixedSize(32, 32)
        logo_label.setPixmap(load_action_icon("app_logo", 32).pixmap(32, 32))
        header_row.addWidget(logo_label)

        brand_col = QVBoxLayout()
        brand_col.setContentsMargins(0, 0, 0, 0)
        brand_col.setSpacing(1)
        title_label = QLabel("CurrencyFlow", content_col)
        title_label.setObjectName("BrandTitle")
        subtitle_label = QLabel("Курсы НБМ (BNM)", content_col)
        subtitle_label.setObjectName("BrandSubtitle")
        brand_col.addWidget(title_label)
        brand_col.addWidget(subtitle_label)
        header_row.addLayout(brand_col, 1)

        self._freshness_badge = FreshnessBadge(content_col)
        header_row.addWidget(self._freshness_badge)

        self._refresh_button = RefreshButton(content_col)
        header_row.addWidget(self._refresh_button)
        main_layout.addLayout(header_row)

        # Inline notification banner
        self._notification_banner = NotificationBanner(content_col)
        main_layout.addWidget(self._notification_banner)

        # Source Card
        source_card = QFrame(content_col)
        source_card.setObjectName("SourceCard")
        source_card_layout = QVBoxLayout(source_card)
        source_card_layout.setContentsMargins(20, 16, 20, 18)
        source_card_layout.setSpacing(10)

        source_header = QLabel("Отдаёте (исходная валюта)", source_card)
        source_header.setObjectName("SectionLabel")
        source_card_layout.addWidget(source_header)

        source_row = QHBoxLayout()
        source_row.setContentsMargins(0, 0, 0, 0)
        source_row.setSpacing(12)

        self._amount_input = AmountInputWidget(source_card)
        source_row.addWidget(self._amount_input, 5)

        self._source_selector = CurrencySelector("Выбор исходной валюты", source_card)
        self._source_selector.set_enabled_state(False)
        source_row.addWidget(self._source_selector, 3, Qt.AlignmentFlag.AlignTop)

        source_card_layout.addLayout(source_row)
        main_layout.addWidget(source_card)

        # Swap Row
        swap_row = QHBoxLayout()
        swap_row.setContentsMargins(12, 0, 12, 0)
        swap_row.setSpacing(12)
        swap_row.addWidget(_make_hairline(content_col), 1)
        self._swap_button = SwapButton(content_col)
        self._swap_button.setEnabled(False)
        swap_row.addWidget(self._swap_button)
        swap_row.addWidget(_make_hairline(content_col), 1)
        main_layout.addLayout(swap_row)

        # Target Card
        target_card = QFrame(content_col)
        target_card.setObjectName("TargetCard")
        target_card_layout = QVBoxLayout(target_card)
        target_card_layout.setContentsMargins(20, 16, 20, 18)
        target_card_layout.setSpacing(10)

        target_header = QLabel("Получаете (целевая валюта)", target_card)
        target_header.setObjectName("SectionLabel")
        target_card_layout.addWidget(target_header)

        target_row = QHBoxLayout()
        target_row.setContentsMargins(0, 0, 0, 0)
        target_row.setSpacing(12)

        self._result_display = ResultDisplayWidget(target_card)
        target_row.addWidget(self._result_display, 5)

        self._target_selector = CurrencySelector("Выбор целевой валюты", target_card)
        self._target_selector.set_enabled_state(False)
        target_row.addWidget(self._target_selector, 3, Qt.AlignmentFlag.AlignTop)

        target_card_layout.addLayout(target_row)
        main_layout.addWidget(target_card)

        # Rate Summary & Primary CTA Card
        summary_card = QFrame(content_col)
        summary_card.setObjectName("RateSummaryCard")
        summary_layout = QHBoxLayout(summary_card)
        summary_layout.setContentsMargins(20, 16, 20, 16)
        summary_layout.setSpacing(16)

        rate_info_col = QVBoxLayout()
        rate_info_col.setContentsMargins(0, 0, 0, 0)
        rate_info_col.setSpacing(4)

        self._rate_equation_label = QLabel("Курс не загружен", summary_card)
        self._rate_equation_label.setObjectName("RateEquationLabel")
        self._rate_equation_label.setWordWrap(True)
        rate_info_col.addWidget(self._rate_equation_label)

        self._rate_meta_label = QLabel(
            "Источник: Национальный банк Молдовы",
            summary_card,
        )
        self._rate_meta_label.setObjectName("RateMetaLabel")
        self._rate_meta_label.setWordWrap(True)
        rate_info_col.addWidget(self._rate_meta_label)

        summary_layout.addLayout(rate_info_col, 1)

        self._convert_button = ConvertButton(summary_card)
        self._convert_button.setEnabled(False)
        summary_layout.addWidget(self._convert_button)

        main_layout.addWidget(summary_card)

        main_layout.addStretch(1)

        # Footer Status Strip
        self._footer_status = FooterStatusWidget(content_col)
        main_layout.addWidget(self._footer_status)

    def _connect_signals(self) -> None:
        self._amount_input.amount_changed.connect(self._vm.set_amount)

        self._source_selector.currency_changed.connect(self._vm.set_source_currency)
        self._target_selector.currency_changed.connect(self._vm.set_target_currency)

        self._swap_button.clicked.connect(self._vm.swap_currencies)
        self._refresh_button.clicked.connect(self.trigger_refresh)
        self._convert_button.clicked.connect(self._on_convert_clicked)
        self._notification_banner.action_triggered.connect(self._on_banner_action)

        self._vm.currencies_changed.connect(self._on_currencies_changed)
        self._vm.selection_changed.connect(self._on_selection_changed)
        self._vm.validation_changed.connect(self._on_validation_changed)
        self._vm.conversion_changed.connect(self._on_conversion_changed)
        self._vm.conversion_invalidated.connect(self._on_conversion_invalidated)
        self._vm.source_state_changed.connect(self._on_source_state_changed)
        self._vm.loading_changed.connect(self._on_loading_changed)
        self._vm.can_convert_changed.connect(self._convert_button.setEnabled)

        self._refresh_controller.finished.connect(self._vm.apply_refresh_outcome)

    @Slot()
    def trigger_refresh(self) -> None:
        """Start background BNM rate refresh if no active refresh is running."""
        if not self._vm.begin_refresh():
            return
        if not self._refresh_controller.start():
            return

    @Slot()
    def _on_convert_clicked(self) -> None:
        self._vm.convert()

    @Slot()
    def _on_banner_action(self) -> None:
        if self._banner_action_mode == "use_cache":
            self._vm.confirm_pending_cache()
        elif self._banner_action_mode == "retry":
            self.trigger_refresh()

    @Slot(list)
    def _on_currencies_changed(self, options: list[CurrencyOptionDTO]) -> None:
        self._source_selector.set_options(options)
        self._target_selector.set_options(options)
        has_currencies = bool(options)
        self._source_selector.set_enabled_state(has_currencies)
        self._target_selector.set_enabled_state(has_currencies)
        self._swap_button.setEnabled(has_currencies)

    @Slot(str, str)
    def _on_selection_changed(self, source_code: str, target_code: str) -> None:
        self._source_selector.set_selected_code(source_code)
        self._target_selector.set_selected_code(target_code)
        self._result_display.set_currency_code(target_code)

    @Slot(object)
    def _on_validation_changed(self, error_message: str | None) -> None:
        self._amount_input.set_validation_error(error_message)

    @Slot(object)
    def _on_conversion_changed(self, outcome: ConversionOutcomeDTO) -> None:
        if not outcome.is_valid or outcome.formatted_display is None:
            self._result_display.set_result(None)
            if not self._vm.has_active_rates:
                self._rate_equation_label.setText("Курс не загружен")
                self._rate_meta_label.setText("Источник: Национальный банк Молдовы")
            else:
                self._rate_equation_label.setText("Расчёт недоступен")
                self._rate_meta_label.setText(
                    "Дата курса будет показана после расчёта · Источник: Национальный банк Молдовы"
                )
            return

        copy_text = (
            f"{outcome.display_amount:.2f}".replace(".", ",")
            if outcome.display_amount is not None
            else outcome.formatted_display
        )
        self._result_display.set_result(outcome.formatted_display, copy_value=copy_text)
        self._rate_equation_label.setText(outcome.pair_rate_text or "")

        if outcome.publication_date is not None:
            pub_str = outcome.publication_date.strftime("%d.%m.%Y")
            freshness_note = (
                "актуальный курс" if outcome.is_current else "неактуальный/архивный курс"
            )
            self._rate_meta_label.setText(
                f"Дата курса: {pub_str} ({freshness_note}) · Источник: {outcome.source_name}"
            )

    @Slot()
    def _on_conversion_invalidated(self) -> None:
        self._result_display.set_result(None)
        if not self._vm.has_active_rates:
            self._rate_equation_label.setText("Курс не загружен")
            self._rate_meta_label.setText("Источник: Национальный банк Молдовы")
            return

        prompt = (
            "Нажмите «Конвертировать» для расчёта"
            if self._convert_button.isEnabled()
            else "Проверьте сумму и выбранные валюты"
        )
        self._rate_equation_label.setText(prompt)
        self._rate_meta_label.setText(
            "Дата курса будет показана после расчёта · Источник: Национальный банк Молдовы"
        )

    @Slot(bool)
    def _on_loading_changed(self, loading: bool) -> None:
        self._refresh_button.set_loading(loading)
        self._footer_status.set_loading(loading)

    @Slot(object)
    def _on_source_state_changed(self, outcome: RatesRefreshOutcomeDTO) -> None:
        self._freshness_badge.update_from_outcome(outcome)
        self._footer_status.update_from_outcome(outcome)

        if outcome.status == SourceStatus.LOADING:
            return

        if outcome.status == SourceStatus.CACHE_AVAILABLE:
            self._banner_action_mode = "use_cache"
            self._notification_banner.show_banner(
                severity="warning",
                title="Требуется подтверждение локального кэша",
                message=outcome.cache_warning or outcome.status_message,
                action_text="Использовать кэш",
            )
            return

        if outcome.status == SourceStatus.ERROR:
            self._banner_action_mode = "retry"
            self._notification_banner.show_banner(
                severity="error",
                title="Не удалось получить актуальные курсы BNM",
                message=outcome.error_message or outcome.status_message,
                action_text="Повторить",
            )
            return

        if outcome.freshness == FreshnessKind.PREVIOUS_DAY_FALLBACK:
            self._banner_action_mode = None
            self._notification_banner.show_banner(
                severity="warning",
                title="Использован последний доступный курс",
                message=outcome.cache_warning or outcome.status_message,
                action_text=None,
            )
            return

        if outcome.freshness == FreshnessKind.CACHED:
            self._banner_action_mode = "retry"
            self._notification_banner.show_banner(
                severity="warning",
                title="Активен локальный кэш курсов",
                message=outcome.cache_warning or outcome.status_message,
                action_text="Проверить сеть",
            )
            return

        self._banner_action_mode = None
        self._notification_banner.hide()

    def resizeEvent(self, event) -> None:  # type: ignore[override]
        super().resizeEvent(event)
        self._freshness_badge.set_compact_mode(self.width() < 560)

    def closeEvent(self, event: QCloseEvent) -> None:
        self._refresh_controller.shutdown()
        super().closeEvent(event)
