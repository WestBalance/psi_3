"""Non-blocking inline notification banner for errors, warnings, and cache prompts."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from src.presentation.widgets.svg_helpers import load_action_icon


class NotificationBanner(QFrame):
    """Inline dismissible notification bar with optional contextual action button."""

    action_triggered = Signal()
    dismissed = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("NotificationBanner")
        self.setProperty("severity", "info")

        layout = QHBoxLayout(self)
        layout.setContentsMargins(14, 12, 12, 12)
        layout.setSpacing(12)

        self._icon_label = QLabel(self)
        self._icon_label.setFixedSize(20, 20)
        self._icon_label.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignHCenter)
        layout.addWidget(self._icon_label)

        text_col = QVBoxLayout()
        text_col.setContentsMargins(0, 0, 0, 0)
        text_col.setSpacing(2)

        self._title_label = QLabel(self)
        self._title_label.setObjectName("NotificationTitle")
        self._title_label.setWordWrap(True)
        text_col.addWidget(self._title_label)

        self._message_label = QLabel(self)
        self._message_label.setObjectName("NotificationMessage")
        self._message_label.setWordWrap(True)
        text_col.addWidget(self._message_label)

        layout.addLayout(text_col, 1)

        self._action_button = QPushButton(self)
        self._action_button.setObjectName("NotificationActionButton")
        self._action_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self._action_button.clicked.connect(self.action_triggered)
        self._action_button.hide()
        layout.addWidget(self._action_button)

        self._close_button = QPushButton(self)
        self._close_button.setObjectName("NotificationCloseButton")
        self._close_button.setFixedSize(28, 28)
        self._close_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self._close_button.setToolTip("Скрыть уведомление")
        self._close_button.setAccessibleName("Скрыть уведомление")
        self._close_button.setIcon(load_action_icon("close", 14))
        self._close_button.clicked.connect(self.dismiss)
        layout.addWidget(self._close_button)

        self.hide()

    @property
    def title_label(self) -> QLabel:
        return self._title_label

    @property
    def message_label(self) -> QLabel:
        return self._message_label

    @property
    def action_button(self) -> QPushButton:
        return self._action_button

    def show_banner(
        self,
        severity: str,
        title: str,
        message: str,
        action_text: str | None = None,
    ) -> None:
        if self.property("severity") != severity:
            self.setProperty("severity", severity)
            self.style().unpolish(self)
            self.style().polish(self)

        icon_name = {
            "error": "alert_triangle",
            "warning": "alert_triangle",
            "success": "check",
            "info": "info",
        }.get(severity, "info")
        self._icon_label.setPixmap(load_action_icon(icon_name, 18).pixmap(18, 18))

        self._title_label.setText(title)
        self._message_label.setText(message)

        if action_text:
            self._action_button.setText(action_text)
            self._action_button.show()
        else:
            self._action_button.hide()

        self.show()

    def dismiss(self) -> None:
        self.hide()
        self.dismissed.emit()
