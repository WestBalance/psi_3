"""Loading, connection, and data freshness status indicator widgets."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from src.application.dtos import FreshnessKind, RatesRefreshOutcomeDTO, SourceStatus
from src.presentation.widgets.svg_helpers import load_action_icon


class FreshnessBadge(QFrame):
    """Pill badge summarizing current rate freshness state."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("FreshnessBadge")
        self.setProperty("state", "idle")
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(10, 5, 10, 5)
        layout.setSpacing(6)
        layout.setSizeConstraint(QHBoxLayout.SizeConstraint.SetFixedSize)

        self._dot = QLabel("●", self)
        self._dot.setObjectName("FreshnessBadgeLabel")
        self._dot.setProperty("state", "idle")
        layout.addWidget(self._dot)

        self._text = QLabel("Ожидание", self)
        self._text.setObjectName("FreshnessBadgeLabel")
        self._text.setProperty("state", "idle")
        layout.addWidget(self._text)

        self._compact_mode: bool = False
        self._last_outcome: RatesRefreshOutcomeDTO | None = None

    @property
    def text_label(self) -> QLabel:
        return self._text

    def set_compact_mode(self, compact: bool) -> None:
        if self._compact_mode != compact:
            self._compact_mode = compact
            if self._last_outcome is not None:
                self.update_from_outcome(self._last_outcome)

    def update_from_outcome(self, outcome: RatesRefreshOutcomeDTO) -> None:
        self._last_outcome = outcome
        if outcome.status == SourceStatus.LOADING:
            state_key = "loading"
            label = "Загрузка..." if self._compact_mode else "Загрузка курсов..."
        elif outcome.freshness == FreshnessKind.CURRENT and outcome.snapshot is not None:
            state_key = "current"
            pub_str = outcome.snapshot.publication_date.strftime("%d.%m.%Y")
            label = "Актуально" if self._compact_mode else f"Актуально · {pub_str}"
        elif (
            outcome.freshness == FreshnessKind.PREVIOUS_DAY_FALLBACK
            and outcome.snapshot is not None
        ):
            state_key = "fallback"
            pub_str = outcome.snapshot.publication_date.strftime("%d.%m.%Y")
            label = "Архив BNM" if self._compact_mode else f"Последний день · {pub_str}"
        elif outcome.freshness == FreshnessKind.CACHED:
            state_key = "cache"
            if outcome.publication_date is not None and not self._compact_mode:
                pub_str = outcome.publication_date.strftime("%d.%m.%Y")
                label = f"Кэш · {pub_str}"
            else:
                label = "Кэш"
        elif outcome.status == SourceStatus.ERROR:
            state_key = "error"
            label = "Ошибка" if self._compact_mode else "Ошибка данных"
        else:
            state_key = "idle"
            label = "Ожидание"

        self._text.setText(label)
        self._text.adjustSize()
        self.adjustSize()
        for widget in (self, self._dot, self._text):
            if widget.property("state") != state_key:
                widget.setProperty("state", state_key)
                widget.style().unpolish(widget)
                widget.style().polish(widget)


class FooterStatusWidget(QWidget):
    """Subtle bottom strip displaying loading progress, connection, and freshness."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        root = QVBoxLayout(self)
        root.setContentsMargins(2, 0, 2, 0)
        root.setSpacing(6)

        self._progress_bar = QProgressBar(self)
        self._progress_bar.setRange(0, 0)
        self._progress_bar.setFixedHeight(3)
        self._progress_bar.setTextVisible(False)
        self._progress_bar.setStyleSheet(
            "QProgressBar { background-color: #1C2533; border: none; border-radius: 1px; }"
            "QProgressBar::chunk { background-color: #5EEAD4; border-radius: 1px; }"
        )
        self._progress_bar.hide()
        root.addWidget(self._progress_bar)

        row = QHBoxLayout()
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(8)

        self._conn_icon = QLabel(self)
        self._conn_icon.setFixedSize(16, 16)
        self._conn_icon.setPixmap(load_action_icon("info", 15).pixmap(15, 15))
        row.addWidget(self._conn_icon)

        self._conn_label = QLabel("Подключение: проверка...", self)
        self._conn_label.setObjectName("FooterStatusLabel")
        row.addWidget(self._conn_label)

        row.addStretch(1)

        self._freshness_label = QLabel("", self)
        self._freshness_label.setObjectName("FooterStatusLabel")
        self._freshness_label.setAlignment(
            Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
        )
        row.addWidget(self._freshness_label)

        root.addLayout(row)

    @property
    def progress_bar(self) -> QProgressBar:
        return self._progress_bar

    @property
    def connection_label(self) -> QLabel:
        return self._conn_label

    @property
    def freshness_label(self) -> QLabel:
        return self._freshness_label

    def set_loading(self, loading: bool) -> None:
        self._progress_bar.setVisible(loading)
        if loading:
            self._conn_icon.setPixmap(load_action_icon("info", 15).pixmap(15, 15))
            self._conn_label.setText("Подключение: запрос к BNM...")

    def update_from_outcome(self, outcome: RatesRefreshOutcomeDTO) -> None:
        if outcome.status == SourceStatus.LOADING:
            self.set_loading(True)
            return

        self._progress_bar.hide()
        if outcome.is_online:
            self._conn_icon.setPixmap(load_action_icon("wifi", 15).pixmap(15, 15))
            self._conn_label.setText("Подключение: онлайн (BNM)")
        else:
            self._conn_icon.setPixmap(load_action_icon("wifi_off", 15).pixmap(15, 15))
            self._conn_label.setText("Подключение: офлайн")

        self._freshness_label.setText(outcome.status_message)
