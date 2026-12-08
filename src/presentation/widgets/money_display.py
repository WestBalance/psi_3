"""Large monetary input and conversion result display widgets."""

from __future__ import annotations

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QFontMetrics
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from src.presentation.widgets.svg_helpers import load_action_icon


class AmountInputWidget(QWidget):
    """Oversized numeric input field paired with inline validation feedback."""

    amount_changed = Signal(str)
    submit_requested = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)

        self._input = QLineEdit(self)
        self._input.setObjectName("AmountInput")
        self._input.setPlaceholderText("0,00")
        self._input.setMinimumHeight(56)
        self._input.setAccessibleName("Сумма для конвертации")
        self._input.setProperty("invalid", False)
        self._input.textChanged.connect(self._on_text_changed)
        self._input.returnPressed.connect(self.submit_requested)
        layout.addWidget(self._input)

        self._error_label = QLabel(self)
        self._error_label.setObjectName("InlineErrorLabel")
        self._error_label.setWordWrap(True)
        self._error_label.hide()
        layout.addWidget(self._error_label)

    @property
    def line_edit(self) -> QLineEdit:
        return self._input

    @property
    def error_label(self) -> QLabel:
        return self._error_label

    def text(self) -> str:
        return self._input.text()

    def set_text(self, value: str) -> None:
        if self._input.text() != value:
            self._input.setText(value)

    def _on_text_changed(self, text: str) -> None:
        self._adjust_input_font(text)
        self.amount_changed.emit(text)

    def _adjust_input_font(self, text: str) -> None:
        length = len(text)
        if length >= 14:
            px = 20
        elif length >= 10:
            px = 24
        else:
            px = 28
        self._input.setStyleSheet(f"font-size: {px}px;")

    def set_validation_error(self, error_message: str | None) -> None:
        has_error = bool(error_message)
        if self._input.property("invalid") != has_error:
            self._input.setProperty("invalid", has_error)
            self._input.style().unpolish(self._input)
            self._input.style().polish(self._input)

        if has_error:
            self._error_label.setText(error_message or "")
            self._error_label.show()
        else:
            self._error_label.clear()
            self._error_label.hide()


class ResultDisplayWidget(QFrame):
    """High-contrast monetary result panel with currency badge and clipboard copy action."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("ResultDisplayFrame")
        self.setMinimumHeight(56)
        self.setProperty("hasResult", False)

        self._raw_copy_value: str = ""
        self._copy_reset_timer = QTimer(self)
        self._copy_reset_timer.setSingleShot(True)
        self._copy_reset_timer.timeout.connect(self._reset_copy_icon)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(6, 4, 8, 4)
        layout.setSpacing(6)

        self._value_label = QLabel("—", self)
        self._value_label.setObjectName("ResultValueLabel")
        self._value_label.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        self._value_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self._value_label.setProperty("placeholder", True)
        self._value_label.setAccessibleName("Итоговая сумма")
        self._value_label.setMinimumWidth(90)
        layout.addWidget(self._value_label, 1)

        self._currency_badge = QLabel("MDL", self)
        self._currency_badge.setObjectName("ResultCurrencyBadge")
        layout.addWidget(self._currency_badge)

        self._copy_button = QPushButton(self)
        self._copy_button.setObjectName("CopyResultButton")
        self._copy_button.setFixedSize(32, 32)
        self._copy_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self._copy_button.setToolTip("Копировать результат")
        self._copy_button.setAccessibleName("Копировать итоговую сумму")
        self._copy_button.setIcon(load_action_icon("copy", 16))
        self._copy_button.setEnabled(False)
        self._copy_button.clicked.connect(self._copy_to_clipboard)
        layout.addWidget(self._copy_button)

    @property
    def value_label(self) -> QLabel:
        return self._value_label

    def set_currency_code(self, code: str) -> None:
        self._currency_badge.setText(code)

    def set_result(self, formatted_display: str | None, copy_value: str | None = None) -> None:
        has_result = bool(formatted_display)
        if has_result:
            text = formatted_display or "—"
            self._adjust_result_font(text)
            self._value_label.setText(text)
            self._raw_copy_value = copy_value or text
            self._copy_button.setEnabled(True)
        else:
            self._value_label.setStyleSheet("")
            self._value_label.setText("—")
            self._raw_copy_value = ""
            self._copy_button.setEnabled(False)

        self._set_dynamic_prop(self, "hasResult", has_result)
        self._set_dynamic_prop(self._value_label, "placeholder", not has_result)

    def resizeEvent(self, event) -> None:  # type: ignore[override]
        super().resizeEvent(event)
        if not self._value_label.property("placeholder"):
            self._adjust_result_font(self._value_label.text())

    def _adjust_result_font(self, text: str) -> None:
        label_w = self._value_label.width()
        avail = max(80, (label_w - 16) if label_w > 40 else (self.width() - 135))
        font = self._value_label.font()
        chosen_px = 15
        for px in (30, 26, 22, 19, 17, 15):
            font.setPixelSize(px)
            font.setBold(True)
            fm = QFontMetrics(font)
            if fm.horizontalAdvance(text) <= avail:
                chosen_px = px
                break
        self._value_label.setStyleSheet(f"font-size: {chosen_px}px;")

    def _copy_to_clipboard(self) -> None:
        if not self._raw_copy_value:
            return
        clipboard = QApplication.clipboard()
        if clipboard is not None:
            clipboard.setText(self._raw_copy_value)
        self._copy_button.setIcon(load_action_icon("check", 16))
        self._copy_button.setToolTip("Скопировано")
        self._copy_reset_timer.start(1500)

    def _reset_copy_icon(self) -> None:
        self._copy_button.setIcon(load_action_icon("copy", 16))
        self._copy_button.setToolTip("Копировать результат")

    @staticmethod
    def _set_dynamic_prop(widget: QWidget, name: str, value: bool) -> None:
        if widget.property(name) != value:
            widget.setProperty(name, value)
            widget.style().unpolish(widget)
            widget.style().polish(widget)
