"""Searchable currency selector widget supporting ISO code and Russian name filtering."""

from __future__ import annotations

from PySide6.QtCore import QEvent, QPoint, QSize, Qt, Signal
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from src.application.dtos import CurrencyOptionDTO
from src.presentation.widgets.svg_helpers import load_action_icon, load_flag_pixmap


class _CurrencyItemRow(QWidget):
    """Rich visual row inside the currency dropdown list."""

    def __init__(self, option: CurrencyOptionDTO, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(10, 6, 10, 6)
        layout.setSpacing(10)

        flag_label = QLabel(self)
        flag_label.setFixedSize(28, 20)
        flag_label.setPixmap(load_flag_pixmap(option.flag_key, 28, 20))
        layout.addWidget(flag_label)

        code_label = QLabel(option.code, self)
        code_label.setFixedWidth(44)
        code_label.setStyleSheet("font-size: 14px; font-weight: 700; color: #F1F5F9;")
        layout.addWidget(code_label)

        name_label = QLabel(option.name_ru, self)
        name_label.setStyleSheet("font-size: 13px; color: #94A3B8;")
        name_label.setMinimumWidth(80)
        layout.addWidget(name_label, 1)

        if option.nominal > 1:
            nominal_label = QLabel(f"{option.nominal} ед.", self)
            nominal_label.setStyleSheet(
                "font-size: 11px; font-weight: 600; color: #5EEAD4; "
                "background-color: #112D32; border-radius: 6px; padding: 2px 6px;"
            )
            layout.addWidget(nominal_label)


class _CurrencyPopup(QFrame):
    """Floating searchable popup listing available BNM currencies."""

    currency_picked = Signal(str)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent, Qt.WindowType.Popup | Qt.WindowType.FramelessWindowHint)
        self.setObjectName("CurrencyPopup")
        self.setMinimumWidth(330)
        self.setMaximumHeight(360)

        self._options: list[CurrencyOptionDTO] = []
        self._selected_code: str = ""

        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)

        search_container = QWidget(self)
        search_layout = QHBoxLayout(search_container)
        search_layout.setContentsMargins(0, 0, 0, 0)
        search_layout.setSpacing(0)

        self._search_input = QLineEdit(self)
        self._search_input.setObjectName("CurrencySearchInput")
        self._search_input.setPlaceholderText("Поиск по коду (EUR) или названию (Евро)...")
        self._search_input.setClearButtonEnabled(True)
        self._search_input.addAction(
            load_action_icon("search", 16),
            QLineEdit.ActionPosition.LeadingPosition,
        )
        self._search_input.textChanged.connect(self._apply_filter)
        self._search_input.installEventFilter(self)
        search_layout.addWidget(self._search_input)
        root.addWidget(search_container)

        self._list_widget = QListWidget(self)
        self._list_widget.setObjectName("CurrencyList")
        self._list_widget.setVerticalScrollMode(QListWidget.ScrollMode.ScrollPerPixel)
        self._list_widget.setUniformItemSizes(False)
        self._list_widget.itemClicked.connect(self._on_item_clicked)
        self._list_widget.itemActivated.connect(self._on_item_clicked)
        root.addWidget(self._list_widget, 1)

        self._empty_label = QLabel("Валюта не найдена", self)
        self._empty_label.setObjectName("CurrencyEmptyLabel")
        self._empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._empty_label.hide()
        root.addWidget(self._empty_label)

    def set_options(self, options: list[CurrencyOptionDTO], selected_code: str) -> None:
        self._options = list(options)
        self._selected_code = selected_code
        self._apply_filter(self._search_input.text())

    def open_below(self, anchor: QWidget) -> None:
        self._search_input.clear()
        self._apply_filter("")
        target_width = max(340, anchor.width() + 70)
        self.setFixedWidth(target_width)
        global_pos = anchor.mapToGlobal(QPoint(0, anchor.height() + 6))
        screen = anchor.screen()
        if screen is not None:
            avail = screen.availableGeometry()
            if global_pos.x() + target_width > avail.right():
                global_pos.setX(max(avail.left() + 8, avail.right() - target_width - 8))
            if global_pos.y() + 340 > avail.bottom():
                above_y = anchor.mapToGlobal(QPoint(0, 0)).y() - 346
                if above_y >= avail.top():
                    global_pos.setY(above_y)
        self.move(global_pos)
        self.show()
        self._search_input.setFocus(Qt.FocusReason.PopupFocusReason)

    def filter_text(self, query: str) -> None:
        """Programmatic helper for setting search query."""
        self._search_input.setText(query)

    def visible_codes(self) -> list[str]:
        """Return currently displayed currency codes after filtering."""
        codes: list[str] = []
        for idx in range(self._list_widget.count()):
            item = self._list_widget.item(idx)
            code = item.data(Qt.ItemDataRole.UserRole)
            if isinstance(code, str):
                codes.append(code)
        return codes

    def _apply_filter(self, query: str) -> None:
        needle = query.strip().casefold()
        self._list_widget.clear()
        matches = [
            opt
            for opt in self._options
            if not needle or needle in opt.code.casefold() or needle in opt.name_ru.casefold()
        ]
        if not matches:
            self._list_widget.hide()
            self._empty_label.show()
            return

        self._empty_label.hide()
        self._list_widget.show()

        selected_row = 0
        for index, option in enumerate(matches):
            item = QListWidgetItem(self._list_widget)
            item.setData(Qt.ItemDataRole.UserRole, option.code)
            item.setSizeHint(QSize(0, 44))
            row_widget = _CurrencyItemRow(option, self._list_widget)
            self._list_widget.addItem(item)
            self._list_widget.setItemWidget(item, row_widget)
            if option.code == self._selected_code:
                selected_row = index

        self._list_widget.setCurrentRow(selected_row)

    def _on_item_clicked(self, item: QListWidgetItem) -> None:
        code = item.data(Qt.ItemDataRole.UserRole)
        if isinstance(code, str):
            self.hide()
            self.currency_picked.emit(code)

    def eventFilter(self, watched: object, event: QEvent) -> bool:
        if watched is self._search_input and event.type() == QEvent.Type.KeyPress:
            key = event.key()  # type: ignore[attr-defined]
            if key in (Qt.Key.Key_Down, Qt.Key.Key_Up):
                count = self._list_widget.count()
                if count > 0:
                    cur = self._list_widget.currentRow()
                    nxt = (cur + 1) % count if key == Qt.Key.Key_Down else (cur - 1) % count
                    self._list_widget.setCurrentRow(nxt)
                return True
            if key in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
                current_item = self._list_widget.currentItem()
                if current_item is not None:
                    self._on_item_clicked(current_item)
                return True
        return super().eventFilter(watched, event)


class CurrencySelector(QWidget):
    """Compact selector button showing flag/icon, ISO code, Russian name, and searchable popup."""

    currency_changed = Signal(str)

    def __init__(self, accessible_label: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._options: list[CurrencyOptionDTO] = []
        self._by_code: dict[str, CurrencyOptionDTO] = {}
        self._selected_code: str = ""

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)

        self._button = QPushButton(self)
        self._button.setObjectName("CurrencySelectorButton")
        self._button.setAccessibleName(accessible_label)
        self._button.setCursor(Qt.CursorShape.PointingHandCursor)
        self._button.setMinimumHeight(56)
        self._button.setMinimumWidth(164)

        btn_layout = QHBoxLayout(self._button)
        btn_layout.setContentsMargins(10, 8, 8, 8)
        btn_layout.setSpacing(8)

        self._flag_label = QLabel(self._button)
        self._flag_label.setFixedSize(28, 20)
        self._flag_label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        btn_layout.addWidget(self._flag_label)

        text_col = QVBoxLayout()
        text_col.setContentsMargins(0, 0, 0, 0)
        text_col.setSpacing(1)

        self._code_label = QLabel("—", self._button)
        self._code_label.setStyleSheet("font-size: 16px; font-weight: 700; color: #F1F5F9;")
        self._code_label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        text_col.addWidget(self._code_label)

        self._name_label = QLabel("Загрузка...", self._button)
        self._name_label.setStyleSheet("font-size: 11px; color: #94A3B8;")
        self._name_label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        text_col.addWidget(self._name_label)

        btn_layout.addLayout(text_col, 1)

        self._chevron_label = QLabel(self._button)
        self._chevron_label.setFixedSize(18, 18)
        self._chevron_label.setPixmap(load_action_icon("chevron_down", 16).pixmap(16, 16))
        self._chevron_label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        btn_layout.addWidget(self._chevron_label)

        self._button.clicked.connect(self._open_popup)
        layout.addWidget(self._button)

        self._popup = _CurrencyPopup(self)
        self._popup.currency_picked.connect(self._on_currency_picked)

    @property
    def selected_code(self) -> str:
        return self._selected_code

    @property
    def popup(self) -> _CurrencyPopup:
        return self._popup

    def set_enabled_state(self, enabled: bool) -> None:
        self._button.setEnabled(enabled)

    def set_options(self, options: list[CurrencyOptionDTO]) -> None:
        self._options = list(options)
        self._by_code = {opt.code: opt for opt in options}
        self._button.setEnabled(bool(options))
        self._refresh_button_display()

    def set_selected_code(self, code: str) -> None:
        self._selected_code = code.strip().upper()
        self._refresh_button_display()

    def resizeEvent(self, event) -> None:  # type: ignore[override]
        super().resizeEvent(event)
        self._refresh_button_display()

    def _refresh_button_display(self) -> None:
        option = self._by_code.get(self._selected_code)
        if option is None:
            self._flag_label.setPixmap(load_flag_pixmap(None, 28, 20))
            self._code_label.setText(self._selected_code or "—")
            self._name_label.setText("Валюта не выбрана" if not self._options else "Нет в списке")
            return

        self._flag_label.setPixmap(load_flag_pixmap(option.flag_key, 28, 20))
        self._code_label.setText(option.code)
        subtitle = option.name_ru
        if option.nominal > 1:
            subtitle = f"{subtitle} · {option.nominal} ед."
        metrics = self._name_label.fontMetrics()
        max_px = max(90, self._button.width() - 78)
        elided = metrics.elidedText(subtitle, Qt.TextElideMode.ElideRight, max_px)
        self._name_label.setText(elided)
        self._button.setToolTip(f"{option.code} — {subtitle}")

    def _open_popup(self) -> None:
        if not self._options:
            return
        self._popup.set_options(self._options, self._selected_code)
        self._popup.open_below(self._button)

    def _on_currency_picked(self, code: str) -> None:
        if code != self._selected_code:
            self.set_selected_code(code)
            self.currency_changed.emit(code)
